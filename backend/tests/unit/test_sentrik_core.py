import pytest

from app.simulation.fleet_simulator import fleet
from app.agents.orchestrator import orchestrator


def test_fleet_has_ten_robots():
    assert len(fleet.get_all()) == 10


def test_fleet_summary():
    summary = fleet.summary()
    assert summary["total"] == 10
    assert summary["average_battery"] > 0


def test_eight_agents_exist():
    agents = [
        orchestrator.monitor,
        orchestrator.anomaly,
        orchestrator.root_cause,
        orchestrator.planner,
        orchestrator.safety,
        orchestrator.execution,
        orchestrator.verification,
        orchestrator.learning,
    ]
    assert len(agents) == 8


def test_incidents_match_fleet_state():
    incidents = orchestrator.inspect_fleet()
    assert len(incidents) == fleet.summary()["incidents"]


def test_recovery_requires_approval():
    incidents = orchestrator.inspect_fleet()

    if not incidents:
        pytest.skip("No active incidents available for recovery test")

    robot_id = incidents[0]["robot_id"]
    result = orchestrator.recover(robot_id, approved=False)

    assert result.get("status") == "approval_required"
    assert result.get("robot_id") == robot_id


def test_unknown_robot_rejected():
    result = orchestrator.recover("RB-999", approved=True)
    assert "error" in result


def test_robot_exists():
    assert fleet.get_robot("RB-001") is not None
