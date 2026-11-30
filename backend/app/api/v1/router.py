from fastapi import APIRouter, HTTPException, Query

from app.agents.orchestrator import orchestrator
from app.simulation.fleet_simulator import fleet
from app.database.store import get_incidents as get_saved_incidents

router = APIRouter(prefix="/api/v1", tags=["SENTRIK Fleet"])


@router.get("/fleet")
def get_fleet():
    return fleet.summary()


@router.get("/robots")
def get_robots():
    return fleet.get_all()


@router.get("/robots/{robot_id}")
def get_robot(robot_id: str):
    robot = fleet.get_robot(robot_id)
    if robot is None:
        raise HTTPException(status_code=404, detail="Robot not found")
    return robot


@router.get("/incidents")
def get_incidents():
    return orchestrator.inspect_fleet()


@router.get("/agents")
def get_agents():
    return [
        agent.name
        for agent in [
            orchestrator.monitor,
            orchestrator.anomaly,
            orchestrator.root_cause,
            orchestrator.planner,
            orchestrator.safety,
            orchestrator.execution,
            orchestrator.verification,
            orchestrator.learning,
        ]
    ]


@router.post("/robots/{robot_id}/recover")
def recover_robot(
    robot_id: str,
    approved: bool = Query(
        default=False,
        description="Explicit operator approval for simulated recovery",
    ),
):
    result = orchestrator.recover(robot_id, approved=approved)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.get("/history")
def get_incident_history():
    return get_saved_incidents()
