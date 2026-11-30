# SENTRIK AI
### Autonomous Fleet Intelligence, Multi-Agent Orchestration & Recovery Platform

<p align="center">
  <strong>Detect. Investigate. Decide. Recover. Verify.</strong>
</p>

SENTRIK AI is a fleet intelligence and recovery platform designed to monitor simulated robotic fleets, identify operational anomalies, investigate potential root causes, prepare recovery plans, and coordinate controlled recovery through a human-in-the-loop approval process.

The platform combines a Python FastAPI backend, a multi-agent orchestration layer, a simulated fleet environment, SQLite incident history, and a React dashboard with live telemetry.

Its central principle is:

**Autonomous intelligence with human control over recovery execution.**

---

## 1. Project Overview

SENTRIK AI provides an integrated workflow for fleet monitoring and incident recovery.

The platform is designed to:

- Monitor robot fleet health and operational status.
- Detect anomalies such as navigation timeouts, route obstructions, and critical battery conditions.
- Investigate potential root causes.
- Generate structured recovery recommendations.
- Validate recovery actions through a safety agent.
- Require explicit operator approval before recovery execution.
- Support operator rejection without executing recovery.
- Verify simulated recovery outcomes.
- Save incident and recovery history.
- Demonstrate repeatable autonomous workflows in a controlled simulation environment.

## 2. Core Architecture

```mermaid
flowchart TD
    A[Robot Fleet Simulation] --> B[Fleet Monitoring Agent]
    B --> C[Anomaly Detection Agent]
    C --> D[Root Cause Investigation Agent]
    D --> E[Recovery Planning Agent]
    E --> F[Safety Validation Agent]
    F --> G{Human Approval}

    G -->|Approve| H[Execution Agent]
    G -->|Reject| J[Record Rejection]

    H --> I[Verification Agent]
    I --> K[Fleet Learning Agent]
    J --> K

    K --> L[(SQLite Incident History)]
    B --> M[FastAPI Backend]
    H --> M
    I --> M
    M --> N[React Dashboard]
```

### Technology stack

| Layer | Technology |
|---|---|
| Backend | Python |
| API framework | FastAPI |
| Frontend | React |
| Frontend language | TypeScript |
| Build tooling | Vite |
| Database | SQLite |
| Real-time communication | WebSocket |
| Testing | Pytest |
| Agent orchestration | Custom Python agents |
| Fleet environment | Robot simulation |

## 3. Multi-Agent Backend

The backend uses eight cooperating agent components.

| Agent | Responsibility |
|---|---|
| Fleet Monitoring Agent | Retrieves fleet information and monitors robot status. |
| Anomaly Detection Agent | Identifies supported operational anomalies. |
| Root Cause Investigation Agent | Maps detected anomalies to possible root causes. |
| Recovery Planning Agent | Produces recovery recommendations. |
| Safety Validation Agent | Checks whether a simulated recovery action is permitted. |
| Execution Agent | Performs the corresponding simulated recovery operation. |
| Verification Agent | Checks whether the simulated recovery succeeded. |
| Fleet Learning Agent | Records incident patterns and produces operational lessons. |

These are orchestrated software components, not eight independently trained AI models.

### Supported anomaly scenarios

| Anomaly | Investigation | Simulated recovery |
|---|---|---|
| `navigation_timeout` | Navigation timeout or localization failure | Pause and re-localize robot |
| `route_obstructed` | Obstacle detected on assigned route | Hold position and request route reassignment |
| `battery_critical` | Battery below safe operating threshold | Send robot to charging station |

## 4. Human-in-the-Loop Recovery

Human approval is a central part of the recovery architecture.

The backend prepares a recovery plan before allowing execution. The dashboard presents the plan to the operator.

### Approval workflow

1. Fleet monitoring identifies an affected robot.
2. Anomaly detection identifies its operational issue.
3. Root cause investigation evaluates the issue.
4. Recovery planning prepares a recommendation.
5. Safety validation checks the proposed action.
6. The backend stores a pending recovery plan in memory.
7. The dashboard requests operator approval.
8. The operator chooses Approve or Reject.
9. Approved recovery proceeds to simulated execution and verification.
10. Rejected recovery is recorded without executing the recovery action.

### Approval and rejection behavior

**When approved:**
- The backend checks for a pending plan.
- It verifies that the robot's anomaly still matches the prepared plan.
- It repeats the safety validation.
- It consumes the pending plan before execution.
- It executes the simulated recovery.
- It verifies the outcome and records the incident.

**When rejected:**
- The pending plan is consumed.
- A rejected incident is recorded.
- Recovery execution is skipped.
- Verification is marked as not executed.
- The robot's operational state is not changed by the rejection operation.

The approval query parameter alone is not an authentication mechanism. Production deployment requires authenticated operator identity and server-enforced authorization.

## 5. Repeatable Autonomous Demo Mode

SENTRIK AI includes a repeatable demonstration workflow.

When Autonomous Mode scans the fleet and finds no active recovery candidates, the dashboard can request a new simulated incident through the demo endpoint.

The current demonstration uses robot `RB-009` and the `navigation_timeout` scenario.

The workflow is:

```text
Start Autonomous Mode
        |
        v
Inspect Fleet
        |
        v
Are there active incidents?
        |
   +----+----+
   |         |
  Yes        No
   |         |
   |    Create Demo Incident
   |         |
   +----+----+
        |
        v
Prepare Recovery Plan
        |
        v
Safety Validation
        |
        v
Human Approval Required
        |
   +----+----+
   |         |
 Approve    Reject
   |         |
   v         v
Execute    Record Rejection
   |
   v
Verify Recovery
   |
   v
Save Incident History
```

**Demo Mode is a simulation feature.** It must not be treated as a mechanism for generating real-world operational incidents.

## 6. Recovery API

The FastAPI backend exposes the following principal endpoints.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/v1/fleet` | Retrieve fleet summary |
| GET | `/api/v1/robots` | List robots |
| GET | `/api/v1/robots/{robot_id}` | Retrieve robot details |
| GET | `/api/v1/incidents` | Inspect fleet incidents |
| GET | `/api/v1/agents` | List agent components |
| POST | `/api/v1/robots/{robot_id}/recover?approved=false` | Prepare a recovery plan |
| POST | `/api/v1/robots/{robot_id}/recover?approved=true` | Approve and execute a pending plan |
| POST | `/api/v1/robots/{robot_id}/recover/reject` | Reject a pending recovery plan |
| POST | `/api/v1/demo/incident` | Create a simulated demo incident |
| GET | `/api/v1/history` | Retrieve saved incident history |

Interactive API documentation is available at:

`http://127.0.0.1:8000/docs`

### Important API behavior

An approval request without a previously prepared pending plan is rejected by the backend.

A recovery plan is invalidated if the robot's anomaly changes before approval.

Pending plans are currently held in application memory. They are not durable across backend restarts.

## 7. Frontend Dashboard

The React dashboard provides an operator interface for fleet intelligence and recovery management.

Key dashboard capabilities include:

- Fleet health and KPI monitoring.
- Robot status and fleet overview.
- Live telemetry updates through WebSocket.
- Incident intelligence.
- Autonomous Mode controls.
- Human approval and rejection interface.
- Recovery pipeline visualization.
- Agent execution status.
- Incident and recovery history.
- Operational activity monitoring.

Dashboard URL:

`http://localhost:5173`

## 8. Project Structure

```text
SentrikAI/
|
|-- backend/
|   |-- app/
|   |   |-- agents/
|   |   |   `-- orchestrator.py
|   |   |-- api/
|   |   |   `-- v1/
|   |   |       `-- router.py
|   |   |-- database/
|   |   |   `-- store.py
|   |   |-- schemas/
|   |   |   `-- robot.py
|   |   `-- simulation/
|   |       `-- fleet_simulator.py
|   `-- tests/
|
|-- frontend/
|   |-- src/
|   |   |-- services/
|   |   |-- types/
|   |   |-- App.tsx
|   |   `-- index.css
|   `-- package.json
|
|-- .venv/
|-- create_demo_incident.py
|-- reset_demo_robot.py
|-- test_recovery_workflow.py
`-- README.md
```

## 9. Installation and Local Setup

### Requirements

- Windows, Linux, or macOS
- Python 3.12 recommended
- Node.js and npm
- Git

### Backend setup

From the project root:

```powershell
cd backend
```

Activate the virtual environment if required:

```powershell
..\.venv\Scripts\Activate.ps1
```

Start the backend:

```powershell
& "..\.venv\Scripts\python.exe" -m uvicorn main:app --reload
```

Backend:

`http://127.0.0.1:8000`

### Frontend setup

Open another terminal:

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

Dashboard:

`http://localhost:5173`

### Production frontend build

```powershell
cd frontend
npm.cmd run build
```

## 10. Testing and Validation

Run backend tests from the project root:

```powershell
$env:PYTHONPATH = "$PWD\backend"
& ".\.venv\Scripts\python.exe" -m pytest backend\tests -q
```

Run the recovery workflow demonstration:

```powershell
$env:PYTHONPATH = "$PWD\backend"
& ".\.venv\Scripts\python.exe" .\test_recovery_workflow.py
```

Build the frontend:

```powershell
cd frontend
npm.cmd run build
```

The verified development test results at the time of this documentation update were:

- Backend: 6 passed, 1 skipped.
- Frontend: production build successful.
- Vite reported a non-blocking large JavaScript bundle advisory.

## 11. Safety, Security and Current Limitations

SENTRIK AI is currently a simulation-oriented MVP.

The following limitations are important:

- Robot operations are simulated; real robot movement is not implemented.
- Recovery planning and anomaly diagnosis use predefined rule-based mappings.
- Pending recovery plans are stored in application memory and are lost after a backend restart.
- The recovery API does not yet provide authenticated operator identity or role-based authorization.
- The Fleet Learning Agent produces operational lessons; it does not train a persistent machine-learning model.
- The demo incident endpoint deliberately creates simulated incidents for demonstrations.
- The system has not been validated as a production robotics safety controller.

Real-world deployment requires additional engineering, including authenticated approvals, durable approval records, hardware integration, ROS 2 safety controls, comprehensive failure testing, observability, and deployment hardening.

## 12. Roadmap

- [ ] Durable pending approval storage
- [ ] Authenticated operator identity
- [ ] Role-based approval authorization
- [ ] Advanced anomaly detection
- [ ] Persistent fleet learning
- [ ] Real robot and ROS 2 integration
- [ ] Advanced recovery policy engine
- [ ] Expanded failure-path testing
- [ ] Improved frontend code splitting
- [ ] Production deployment and monitoring

## 13. Project Philosophy

SENTRIK AI is built around a simple operational principle:

**Intelligence should accelerate decisions, but critical recovery actions should remain under human control.**

The goal is to develop a reliable fleet intelligence platform that can observe, investigate, recommend, and verify recovery operations while maintaining operator oversight.

---

**Project:** SENTRIK AI
**Domain:** Autonomous Fleet Intelligence
**Architecture:** Multi-Agent Orchestration
**Backend:** Python and FastAPI
**Frontend:** React and TypeScript
**Database:** SQLite
**Environment:** Simulation MVP
