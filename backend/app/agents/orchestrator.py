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
            return fleet.update_robot(
                robot.robot_id,
                status=RobotStatus.IDLE,
                speed=0,
                health="warning",
                last_event="charging_requested",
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
            return current.last_event == "charging_requested"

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
        safe = self.safety.run(robot, anomaly)

        if not safe:
            return {"error": "Safety validation failed"}

        if not approved:
            return {
                "status": "approval_required",
                "robot_id": robot_id,
                "anomaly": anomaly,
                "root_cause": cause,
                "recovery_plan": plan,
                "safety_approved": True,
                "message": "Explicit operator approval required to execute",
            }

        original_robot = robot
        updated = self.execution.run(robot, anomaly)

        verified = (
            updated is not None
            and self.verification.run(original_robot, anomaly)
        )

        incident = Incident(
            incident_id=str(uuid4()),
            robot_id=robot_id,
            anomaly=anomaly,
            root_cause=cause,
            severity="critical" if anomaly == "battery_critical" else "high",
            recovery_action=plan,
            status="recovered" if verified else "verification_failed",
            safety_approved=True,
            verification="passed" if verified else "failed",
        )

        self.incidents.append(incident)
        save_incident(incident)
        save_robot(updated)
        learning = self.learning.run(incident)

        return {
            "incident": incident,
            "verified": verified,
            "learning": learning,
        }


orchestrator = AgentOrchestrator()

