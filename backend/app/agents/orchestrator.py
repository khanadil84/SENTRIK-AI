from uuid import uuid4

from app.schemas.robot import Incident, RobotStatus
from app.simulation.fleet_simulator import fleet
from app.database.store import save_incident, save_robot


class FleetMonitoringAgent:
    name = "Fleet Monitoring Agent"

    def run(self):
        return fleet.get_all()


class AnomalyDetectionAgent:
    name = "Anomaly Detection Agent"

    def run(self, robot):
        if robot.status in {
            RobotStatus.STUCK,
            RobotStatus.BLOCKED,
            RobotStatus.LOW_BATTERY,
        }:
            return robot.last_event
        return None


class RootCauseAgent:
    name = "Root Cause Investigation Agent"

    def run(self, anomaly):
        causes = {
            "navigation_timeout": "Navigation timeout or localization failure",
            "route_obstructed": "Obstacle detected on the assigned route",
            "battery_critical": "Battery charge below safe operating threshold",
        }
        return causes.get(anomaly, "Cause requires operator investigation")


class RecoveryPlanningAgent:
    name = "Recovery Planning Agent"

    def run(self, anomaly):
        plans = {
            "navigation_timeout": "Pause and re-localize robot",
            "route_obstructed": "Hold position and request route reassignment",
            "battery_critical": "Send robot to charging station",
        }
        return plans.get(anomaly, "Request human inspection")


class SafetyValidationAgent:
    name = "Safety Validation Agent"

    def run(self, robot, anomaly):
        # The MVP only permits these non-motion recovery simulations.
        # Real movement commands require a ROS 2 safety controller.
        safe_actions = {
            "navigation_timeout",
            "route_obstructed",
            "battery_critical",
        }
        return (
            anomaly in safe_actions
            and robot.status != RobotStatus.MAINTENANCE
        )


class ExecutionAgent:
    name = "Execution Agent"

    def run(self, robot, anomaly):
        if anomaly == "navigation_timeout":
            return fleet.update_robot(
                robot.robot_id,
                status=RobotStatus.IDLE,
                speed=0,
                health="healthy",
                last_event="relocalized_simulation",
            )

        if anomaly == "route_obstructed":
            return fleet.update_robot(
                robot.robot_id,
                status=RobotStatus.MOVING,
                x=robot.x + 2,
                speed=0.8,
                health="healthy",
                last_event="alternate_route_simulated",
            )

        if anomaly == "battery_critical":
            # Simulated charging completes to a safe threshold.
            return fleet.update_robot(
                robot.robot_id,
                status=RobotStatus.IDLE,
                battery=max(float(robot.battery), 80.0),
                speed=0,
                health="healthy",
                last_event="charging_completed_simulation",
            )

        return None


class VerificationAgent:
    name = "Verification Agent"

    def run(self, robot, anomaly):
        current = fleet.get_robot(robot.robot_id)
        if current is None:
            return False

        if anomaly == "navigation_timeout":
            return current.last_event == "relocalized_simulation"

        if anomaly == "route_obstructed":
            return current.last_event == "alternate_route_simulated"

        if anomaly == "battery_critical":
            return (
                current.last_event == "charging_completed_simulation"
                and current.battery >= 80
                and current.health == "healthy"
            )

        return False


class FleetLearningAgent:
    name = "Fleet Learning Agent"

    def run(self, incident):
        return {
            "pattern": incident.anomaly,
            "lesson": f"Record and monitor recurring {incident.anomaly} events",
        }


class AgentOrchestrator:
    def __init__(self):
        self.monitor = FleetMonitoringAgent()
        self.anomaly = AnomalyDetectionAgent()
        self.root_cause = RootCauseAgent()
        self.planner = RecoveryPlanningAgent()
        self.safety = SafetyValidationAgent()
        self.execution = ExecutionAgent()
        self.verification = VerificationAgent()
        self.learning = FleetLearningAgent()
        self.incidents = []
        self.pending_plans = {}

    def inspect_fleet(self):
        results = []

        for robot in self.monitor.run():
            anomaly = self.anomaly.run(robot)
            if not anomaly:
                continue

            results.append({
                "robot_id": robot.robot_id,
                "anomaly": anomaly,
                "root_cause": self.root_cause.run(anomaly),
                "severity": (
                    "critical" if anomaly == "battery_critical" else "high"
                ),
            })

        return results

    def recover(self, robot_id: str, approved: bool = False):
        robot = fleet.get_robot(robot_id)
        if robot is None:
            return {"error": "Robot not found"}

        anomaly = self.anomaly.run(robot)
        if not anomaly:
            return {"error": "No active anomaly found"}

        cause = self.root_cause.run(anomaly)
        plan = self.planner.run(anomaly)
        if not self.safety.run(robot, anomaly):
            return {"error": "Safety validation failed"}

        if not approved:
            self.pending_plans[robot_id] = {
                "anomaly": anomaly,
                "root_cause": cause,
                "recovery_plan": plan,
            }
            return {
                "status": "approval_required",
                "robot_id": robot_id,
                "anomaly": anomaly,
                "root_cause": cause,
                "recovery_plan": plan,
                "safety_approved": True,
                "message": "Explicit operator approval required to execute",
                "stages": [
                    {"agent": "Fleet Monitoring Agent", "status": "completed"},
                    {"agent": "Anomaly Detection Agent", "status": "completed"},
                    {"agent": "Root Cause Investigation Agent", "status": "completed"},
                    {"agent": "Recovery Planning Agent", "status": "completed"},
                    {"agent": "Safety Validation Agent", "status": "completed"},
                    {"agent": "Human Approval", "status": "pending"},
                    {"agent": "Execution Agent", "status": "waiting"},
                    {"agent": "Verification Agent", "status": "waiting"},
                    {"agent": "Fleet Learning Agent", "status": "waiting"},
                ],
            }

        pending = self.pending_plans.get(robot_id)
        if pending is None:
            return {"error": "No pending recovery plan. Prepare a plan before approving."}

        if pending["anomaly"] != anomaly:
            self.pending_plans.pop(robot_id, None)
            return {"error": "Robot condition changed. Prepare a new recovery plan."}

        if not self.safety.run(robot, anomaly):
            self.pending_plans.pop(robot_id, None)
            return {"error": "Safety validation failed. Approval cancelled."}

        # Consume the pending approval before execution to prevent replay.
        self.pending_plans.pop(robot_id, None)

        updated = self.execution.run(robot, anomaly)
        verified = (
            updated is not None
            and self.verification.run(robot, anomaly)
        )

        incident = Incident(
            incident_id=str(uuid4()),
            robot_id=robot_id,
            anomaly=anomaly,
            root_cause=pending["root_cause"],
            severity="critical" if anomaly == "battery_critical" else "high",
            recovery_action=pending["recovery_plan"],
            status="recovered" if verified else "verification_failed",
            safety_approved=True,
            verification="passed" if verified else "failed",
        )

        self.incidents.append(incident)
        save_incident(incident)
        if updated is not None:
            save_robot(updated)
        learning = self.learning.run(incident)

        return {
            "status": incident.status,
            "incident": incident,
            "verified": verified,
            "learning": learning,
            "stages": [
                {"agent": "Fleet Monitoring Agent", "status": "completed"},
                {"agent": "Anomaly Detection Agent", "status": "completed"},
                {"agent": "Root Cause Investigation Agent", "status": "completed"},
                {"agent": "Recovery Planning Agent", "status": "completed"},
                {"agent": "Safety Validation Agent", "status": "completed"},
                {"agent": "Human Approval", "status": "approved"},
                {"agent": "Execution Agent", "status": "completed" if updated is not None else "failed"},
                {"agent": "Verification Agent", "status": "completed" if verified else "failed"},
                {"agent": "Fleet Learning Agent", "status": "completed"},
            ],
        }

    def reject_recovery(self, robot_id: str):
        pending = self.pending_plans.get(robot_id)
        if pending is None:
            return {"error": "No pending recovery plan to reject"}

        robot = fleet.get_robot(robot_id)
        if robot is None:
            self.pending_plans.pop(robot_id, None)
            return {"error": "Robot not found"}

        current_anomaly = self.anomaly.run(robot)
        if current_anomaly != pending["anomaly"]:
            self.pending_plans.pop(robot_id, None)
            return {"error": "Robot condition changed. The pending plan was cancelled."}

        # Rejection consumes the plan and never calls the execution agent.
        self.pending_plans.pop(robot_id, None)

        incident = Incident(
            incident_id=str(uuid4()),
            robot_id=robot_id,
            anomaly=pending["anomaly"],
            root_cause=pending["root_cause"],
            severity="critical" if pending["anomaly"] == "battery_critical" else "high",
            recovery_action=pending["recovery_plan"],
            status="rejected",
            safety_approved=False,
            verification="not_executed",
        )
        save_incident(incident)

        return {
            "status": "rejected",
            "robot_id": robot_id,
            "incident": incident.model_dump(mode="json"),
            "message": "Operator rejected recovery. No recovery action was executed.",
            "stages": [
                {"agent": "Fleet Monitoring Agent", "status": "completed"},
                {"agent": "Anomaly Detection Agent", "status": "completed"},
                {"agent": "Root Cause Investigation Agent", "status": "completed"},
                {"agent": "Recovery Planning Agent", "status": "completed"},
                {"agent": "Safety Validation Agent", "status": "completed"},
                {"agent": "Human Approval", "status": "rejected"},
                {"agent": "Execution Agent", "status": "skipped"},
                {"agent": "Verification Agent", "status": "skipped"},
                {"agent": "Fleet Learning Agent", "status": "completed"},
            ],
        }



orchestrator = AgentOrchestrator()

