import { useEffect, useMemo, useState } from "react";
import {
  Activity, Bot, Boxes, CheckCircle2, ChevronRight, CircleAlert,
  Cpu, Gauge, LayoutDashboard, Play, Radio, RefreshCw,
  ShieldCheck, Siren, Terminal, Zap
} from "lucide-react";
import {
  Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis
} from "recharts";
import "./index.css";

const API = "http://127.0.0.1:8000";
const WS = "ws://127.0.0.1:8000/ws/fleet";

type Robot = {
  robot_id: string;
  status?: string;
  battery?: number;
  health?: string;
  speed?: number;
  last_event?: string;
};

type Incident = {
  incident_id?: string;
  robot_id?: string;
  anomaly_type?: string;
  severity?: string;
  status?: string;
  description?: string;
};

const agents = [
  "Fleet Monitoring", "Anomaly Detection", "Root Cause Investigation",
  "Recovery Planning", "Safety Validation", "Execution",
  "Verification", "Fleet Learning"
];

async function getData(path: string) {
  const response = await fetch(`${API}${path}`);
  if (!response.ok) throw new Error(`${path}: HTTP ${response.status}`);
  return response.json();
}

function listFrom(data: any, keys: string[] = []) {
  if (Array.isArray(data)) return data;
  for (const key of keys) if (Array.isArray(data?.[key])) return data[key];
  return [];
}

export default function App() {
  const [robots, setRobots] = useState<Robot[]>([]);
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [history, setHistory] = useState<any[]>([]);
  const [fleet, setFleet] = useState<any>({});
  const [agentData, setAgentData] = useState<any[]>([]);
  const [connected, setConnected] = useState(false);
  const [busy, setBusy] = useState(false);
  const [pending, setPending] = useState<string | null>(null);
  const [recoveryQueue, setRecoveryQueue] = useState<string[]>([]);
  const [mode, setMode] = useState(false);
  const [logs, setLogs] = useState<string[]>(["SENTRIK AI command center initialized."]);
  const [error, setError] = useState("");

  const log = (message: string) => {
    setLogs(old => [`${new Date().toLocaleTimeString()}  ${message}`, ...old].slice(0, 30));
  };

  async function refresh() {
    try {
      const [f, r, i, a, h] = await Promise.all([
        getData("/api/v1/fleet"),
        getData("/api/v1/robots"),
        getData("/api/v1/incidents"),
        getData("/api/v1/agents"),
        getData("/api/v1/history")
      ]);
      setFleet(f?.summary ?? f ?? {});
      setRobots(listFrom(r, ["robots", "items"]));
      setIncidents(listFrom(i, ["incidents", "items"]));
      setAgentData(listFrom(a, ["agents", "items"]));
      setHistory(listFrom(h, ["history", "items", "records"]));
      setError("");
    } catch (e) {
      setError("Backend unavailable. Start the FastAPI server on port 8000.");
    }
  }

  useEffect(() => {
    refresh();
    const timer = window.setInterval(refresh, 8000);
    let socket: WebSocket | null = null;
    let retry: number;
    let stopped = false;

    const connect = () => {
      if (stopped) return;
      socket = new WebSocket(WS);
      socket.onopen = () => setConnected(true);
      socket.onclose = () => {
        setConnected(false);
        if (!stopped) retry = window.setTimeout(connect, 3000);
      };
      socket.onerror = () => setConnected(false);
      socket.onmessage = event => {
        try {
          const data = JSON.parse(event.data);
          if (data.robots) setRobots(data.robots);
          if (data.summary) setFleet(data.summary);
        } catch { /* Ignore malformed telemetry messages. */ }
      };
    };
    connect();
    return () => {
      stopped = true;
      window.clearInterval(timer);
      window.clearTimeout(retry);
      socket?.close();
    };
  }, []);

  const activeIncidents = useMemo(
    () => incidents.filter(i => !["recovered", "resolved", "closed"].includes((i.status || "").toLowerCase())),
    [incidents]
  );

  const value = (key: string, fallback: number) => {
    const n = Number(fleet?.[key]);
    return Number.isFinite(n) ? n : fallback;
  };

  async function prepareRecovery(robotId: string) {
    if (!robotId || busy) return;
    setBusy(true);
    try {
      const response = await fetch(`${API}/api/v1/robots/${encodeURIComponent(robotId)}/recover?approved=false`, { method: "POST" });
      const result = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(result.detail || `HTTP ${response.status}`);
      if (result.status !== "approval_required") {
        throw new Error(result.message || "Backend did not prepare an approval request.");
      }
      setPending(robotId);
      log(`Recovery plan requested for ${robotId}. Operator approval required.`);
    } catch (e: any) {
      log(`Could not prepare recovery: ${e.message}`);
    } finally {
      setBusy(false);
    }
  }

  async function approveRecovery() {
    if (!pending || busy) return;
    setBusy(true);
    try {
      const response = await fetch(`${API}/api/v1/robots/${encodeURIComponent(pending)}/recover?approved=true`, { method: "POST" });
      const result = await response.json();
      if (!response.ok) throw new Error(result.detail || `HTTP ${response.status}`);
      log(`Recovery response received for ${pending}: ${result.status || "request completed"}.`);
      setPending(null);
      await refresh();

      const nextRobot = recoveryQueue[0];
      if (nextRobot) {
        setRecoveryQueue(current => current.slice(1));
        const planResponse = await fetch(
          `${API}/api/v1/robots/${encodeURIComponent(nextRobot)}/recover?approved=false`,
          { method: "POST" }
        );
        const planResult = await planResponse.json();
        if (!planResponse.ok) throw new Error(planResult.detail || `HTTP ${planResponse.status}`);
        setPending(nextRobot);
        log(`Next recovery plan ready for ${nextRobot}. Operator approval required.`);
      } else {
        setMode(false);
        log("Autonomous recovery queue completed.");
      }
    } catch (e: any) {
      log(`Recovery failed: ${e.message}`);
    } finally {
      setBusy(false);
    }
  }

  async function startAutonomous() {
    if (mode) {
      setMode(false);
      log("Autonomous analysis paused by operator.");
      return;
    }
    setMode(true);
    log("Autonomous analysis started. Scanning the complete fleet.");
    try {
      let discovered = listFrom(await getData("/api/v1/incidents"));

      // Demo mode: create a fresh simulated incident when the fleet is healthy.
      if (discovered.length === 0) {
        const demoResponse = await fetch(`${API}/api/v1/demo/incident`, {
          method: "POST",
        });
        const demoResult = await demoResponse.json().catch(() => ({}));
        if (!demoResponse.ok) {
          throw new Error(demoResult.detail || `Demo incident HTTP ${demoResponse.status}`);
        }
        log("Demo incident created for RB-009. Starting AI investigation.");
        discovered = listFrom(await getData("/api/v1/incidents"));
      }
      const robotIds = [...new Set(
        discovered.map((item: any) => item.robot_id).filter(Boolean)
      )];

      await refresh();

      if (robotIds.length === 0) {
        setMode(false);
        setRecoveryQueue([]);
        log("Fleet scan complete. No eligible incidents found.");
        return;
      }

      setRecoveryQueue(robotIds.slice(1));
      log(`Fleet scan complete. ${robotIds.length} recovery candidate(s) found.`);
      log("Recovery actions will be presented one at a time for operator approval.");
      await prepareRecovery(robotIds[0]);
    } catch (e: any) {
      setMode(false);
      log(`Autonomous analysis failed: ${e.message}`);
    }
  }

  const chartData = [
    { time: "Now - 5", fleet: Math.max(0, value("active", 4) - 1) },
    { time: "Now - 4", fleet: value("active", 4) },
    { time: "Now - 3", fleet: value("active", 4) + 1 },
    { time: "Now - 2", fleet: value("active", 4) },
    { time: "Now - 1", fleet: value("active", 4) },
    { time: "Now", fleet: value("active", 4) }
  ];

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand"><div className="brand-mark"><Cpu size={23}/></div><div><b>SENTRIK<span> AI</span></b><small>FLEET INTELLIGENCE</small></div></div>
        <div className="nav-label">WORKSPACE</div>
        <div className="nav-item selected"><LayoutDashboard size={18}/> Command Center</div>
        <div className="nav-item"><Bot size={18}/> Fleet Operations</div>
        <div className="nav-item"><Siren size={18}/> Incident Intelligence <span className="nav-count">{activeIncidents.length}</span></div>
        <div className="nav-item"><Boxes size={18}/> Autonomous Agents</div>
        <div className="nav-item"><ShieldCheck size={18}/> Recovery Operations</div>
        <div className="nav-item"><Activity size={18}/> Recovery History</div>
        <div className="nav-label system-label">SYSTEM</div>
        <div className="nav-item"><Gauge size={18}/> System Health</div>
        <div className="sidebar-bottom"><div className="operator"><div className="operator-avatar">OP</div><div><b>Fleet Operator</b><small>Control access</small></div><span className="online-dot"/></div><small className="version">SENTRIK AI · MVP 1.0</small></div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div><div className="breadcrumb">WORKSPACE <ChevronRight size={13}/> COMMAND CENTER</div><h1>Fleet Command Center</h1><p>Autonomous fleet intelligence and operational overview.</p></div>
          <div className="top-actions"><div className={`connection ${connected ? "connected" : ""}`}><span/> {connected ? "LIVE TELEMETRY" : "CONNECTING"}</div><button className="icon-button" onClick={refresh} title="Refresh data"><RefreshCw size={17}/></button><div className="date-label">30 NOV 2026</div></div>
        </header>

        {error && <div className="error-banner"><CircleAlert size={17}/>{error}</div>}

        <section className="hero-panel">
          <div className="hero-copy"><div className="eyebrow"><span className="pulse"/> AUTONOMOUS OPERATIONS PLATFORM</div><h2>Intelligence in motion.<br/><span>Control at every step.</span></h2><p>Monitor fleet health, investigate anomalies, and coordinate safe recovery operations from one command center.</p><div className="hero-actions"><button className={`primary-button ${mode ? "active-mode" : ""}`} onClick={startAutonomous} disabled={busy}><Play size={16}/>{mode ? "Pause Analysis" : "Start Autonomous Mode"}</button><span className="approval-note"><ShieldCheck size={15}/> Human approval required for every recovery</span></div></div>
          <div className="hero-visual"><div className="orbit orbit-one"/><div className="orbit orbit-two"/><div className="core"><Cpu size={38}/></div><div className="orbit-node node-a"><Bot size={17}/></div><div className="orbit-node node-b"><Radio size={17}/></div><div className="orbit-node node-c"><ShieldCheck size={17}/></div><div className="orbit-node node-d"><Zap size={17}/></div><div className="visual-caption">FLEET INTELLIGENCE CORE <span>● ONLINE</span></div></div>
        </section>

        <section className="section-heading"><div><span className="eyebrow">REAL-TIME OVERVIEW</span><h3>Fleet performance</h3></div><span className="muted"><Radio size={14}/> {connected ? "WebSocket connected" : "REST polling enabled"}</span></section>
        <section className="metrics-grid">
          <Metric icon={<Bot/>} label="TOTAL ROBOTS" value={value("total", robots.length)} detail="Registered fleet units" color="blue"/>
          <Metric icon={<Activity/>} label="ACTIVE ROBOTS" value={value("active", robots.filter(r => (r.status || "").toLowerCase() === "moving").length)} detail="Currently operational" color="green"/>
          <Metric icon={<CircleAlert/>} label="OPEN INCIDENTS" value={activeIncidents.length} detail="Require attention" color="orange"/>
          <Metric icon={<Gauge/>} label="AVG. BATTERY" value={`${value("average_battery", 0).toFixed(1)}%`} detail="Fleet-wide average" color="purple"/>
        </section>

        <section className="content-grid">
          <div className="panel fleet-panel">
            <div className="panel-header"><div><span className="eyebrow">LIVE TELEMETRY</span><h3>Robot fleet</h3></div><span className="live-tag"><span/> LIVE</span></div>
            <div className="table-wrap"><table><thead><tr><th>ROBOT ID</th><th>STATUS</th><th>BATTERY</th><th>HEALTH</th><th>ACTION</th></tr></thead><tbody>
              {robots.map(robot => <tr key={robot.robot_id}><td className="robot-id"><span className="robot-icon"><Bot size={15}/></span>{robot.robot_id}</td><td><span className={`status ${(robot.status || "unknown").toLowerCase()}`}>{robot.status || "Unknown"}</span></td><td><div className="battery-cell"><div className="battery-track"><span style={{width:`${Math.max(0, Math.min(100, Number(robot.battery || 0)))}%`}}/></div>{Number(robot.battery || 0).toFixed(0)}%</div></td><td><span className="health-dot"/> {robot.health || "Unknown"}</td><td>
  {["stuck", "blocked", "low_battery"].includes((robot.status || "").toLowerCase()) ? (
    <button className="text-action" onClick={() => prepareRecovery(robot.robot_id)} disabled={busy}>
      Plan recovery
    </button>
  ) : (
    <span className="muted">No action required</span>
  )}
</td></tr>)}
              {robots.length === 0 && <tr><td colSpan={5} className="empty-state">Waiting for robot telemetry from backend...</td></tr>}
            </tbody></table></div>
          </div>
          <div className="panel chart-panel"><div className="panel-header"><div><span className="eyebrow">OPERATIONAL SIGNAL</span><h3>Fleet activity</h3></div><span className="chart-period">LIVE</span></div><div className="chart-summary"><b>{value("active", 0)}</b><span> active units</span></div><div className="chart-area"><ResponsiveContainer width="100%" height="100%"><AreaChart data={chartData}><defs><linearGradient id="fleetFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#36d6b0" stopOpacity={0.3}/><stop offset="95%" stopColor="#36d6b0" stopOpacity={0}/></linearGradient></defs><CartesianGrid stroke="#253449" strokeDasharray="3 5" vertical={false}/><XAxis dataKey="time" tick={{fill:"#8293a9",fontSize:10}} axisLine={false} tickLine={false}/><YAxis hide/><Tooltip contentStyle={{background:"#111e2e",border:"1px solid #2a3b50",borderRadius:8}}/><Area type="monotone" dataKey="fleet" stroke="#36d6b0" strokeWidth={2} fill="url(#fleetFill)"/></AreaChart></ResponsiveContainer></div><div className="chart-foot"><span><i className="legend-dot"/> Active robot count</span><span>Telemetry snapshot</span></div></div>
        </section>

        <section className="content-grid lower-grid">
          <div className="panel incidents-panel"><div className="panel-header"><div><span className="eyebrow">THREAT & ANOMALY DETECTION</span><h3>Incident intelligence</h3></div><span className="incident-count">{activeIncidents.length} OPEN</span></div>
            {activeIncidents.slice(0, 5).map((incident, index) => <div className="incident-row" key={incident.incident_id || index}><div className="incident-symbol"><Siren size={17}/></div><div className="incident-info"><b>{incident.anomaly_type || "Fleet anomaly"}</b><small>{incident.robot_id || "Unknown robot"} · {incident.description || "Investigation required"}</small></div><span className={`severity ${(incident.severity || "medium").toLowerCase()}`}>{incident.severity || "medium"}</span></div>)}
            {activeIncidents.length === 0 && <div className="empty-state">No open incidents reported by the backend.</div>}
          </div>
          <div className="panel agents-panel"><div className="panel-header"><div><span className="eyebrow">MULTI-AGENT SYSTEM</span><h3>Agent intelligence</h3></div><span className="agent-total">08 AGENTS</span></div><div className="agent-grid">{agents.map((name) => {const found = agentData.find(a => (a.name || a.agent_name || "").toLowerCase().includes(name.toLowerCase().split(" ")[0])); return <div className="agent-chip" key={name}><span className={`agent-indicator ${(found?.status || "").toLowerCase() === "running" ? "running" : ""}`}/><span>{name}</span><small>{found?.status || "READY"}</small></div>})}</div></div>
        </section>

        <section className="content-grid bottom-grid">
          <div className="panel approval-panel"><div className="panel-header"><div><span className="eyebrow">HUMAN-IN-THE-LOOP</span><h3>Recovery approval</h3></div><ShieldCheck size={20} className="green-icon"/></div>
            {pending ? <><div className="approval-alert"><ShieldCheck size={20}/><div><b>Operator approval required</b><small>Recovery plan requested for robot {pending}. Review and approve before execution.</small></div></div><div className="approval-actions"><button className="approve-button" onClick={approveRecovery} disabled={busy}><CheckCircle2 size={15}/> Approve & execute</button><button className="reject-button" onClick={async () => {
              if (!pending || busy) return;
              const robotId = pending;
              setBusy(true);
              try {
                const response = await fetch(`${API}/api/v1/robots/${encodeURIComponent(robotId)}/recover/reject`, { method: "POST" });
                const result = await response.json();
                if (!response.ok) throw new Error(result.detail || `HTTP ${response.status}`);
                log(`Backend confirmed rejection for ${robotId}. No recovery action executed.`);
                setPending(null);
                await refresh();

                const nextRobot = recoveryQueue[0];
                if (nextRobot) {
                  setRecoveryQueue(current => current.slice(1));
                  const planResponse = await fetch(
                    `${API}/api/v1/robots/${encodeURIComponent(nextRobot)}/recover?approved=false`,
                    { method: "POST" }
                  );
                  const planResult = await planResponse.json();
                  if (!planResponse.ok) throw new Error(planResult.detail || `HTTP ${planResponse.status}`);
                  setPending(nextRobot);
                  log(`Next recovery plan ready for ${nextRobot}. Operator approval required.`);
                } else {
                  setMode(false);
                  log("Autonomous recovery queue completed.");
                }
              } catch (e: any) {
                log(`Rejection failed: ${e.message}`);
              } finally {
                setBusy(false);
              }
            }}>Reject</button></div></> : <div className="empty-state">No recovery awaiting approval. Select a robot or start Autonomous Mode to prepare a plan.</div>}
          </div>
          <div className="panel console-panel"><div className="panel-header"><div><span className="eyebrow">SYSTEM ACTIVITY</span><h3><Terminal size={16}/> Live event console</h3></div><span className="console-live">● STREAM</span></div><div className="console-lines">{logs.slice(0, 7).map((line, i) => <div className="console-line" key={i}><span>{line.slice(0, 8)}</span>{line.slice(10)}</div>)}</div></div>
        </section>
        <section className="panel history-panel">
          <div className="panel-header">
            <div>
              <span className="eyebrow">PERSISTENT OPERATION RECORDS</span>
              <h3>Recovery History</h3>
            </div>
            <span className="agent-total">{history.length} RECORDS</span>
          </div>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>ROBOT</th>
                  <th>ANOMALY</th>
                  <th>RECOVERY ACTION</th>
                  <th>STATUS</th>
                  <th>SAFETY</th>
                  <th>VERIFICATION</th>
                  <th>TIMESTAMP</th>
                </tr>
              </thead>
              <tbody>
                {history.map((record, index) => (
                  <tr key={record.incident_id || index}>
                    <td className="robot-id">{record.robot_id || "—"}</td>
                    <td>{record.anomaly || "—"}</td>
                    <td>{record.recovery_action || "—"}</td>
                    <td>
                      <span className={`status ${(record.status || "unknown").toLowerCase()}`}>
                        {record.status || "Unknown"}
                      </span>
                    </td>
                    <td>{Number(record.safety_approved) === 1 ? "Approved" : "Not approved"}</td>
                    <td>{record.verification || "—"}</td>
                    <td>{record.created_at || "—"}</td>
                  </tr>
                ))}
                {history.length === 0 && (
                  <tr><td colSpan={7} className="empty-state">No recovery records available yet.</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </section>

        <footer><span>SENTRIK AI <b>·</b> Autonomous Fleet Intelligence Platform</span><span><span className="footer-dot"/> SIMULATION ENVIRONMENT · HUMAN APPROVAL ENABLED</span></footer>
      </main>
    </div>
  );
}

function Metric({icon,label,value,detail,color}:{icon:React.ReactNode,label:string,value:any,detail:string,color:string}) {
  return <div className="metric-card"><div className={`metric-icon ${color}`}>{icon}</div><div className="metric-label">{label}</div><div className="metric-value">{value}</div><div className="metric-detail">{detail}</div></div>;
}
