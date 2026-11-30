from enum import Enum
from pydantic import BaseModel, Field


class RobotStatus(str, Enum):
    IDLE = "idle"
    MOVING = "moving"
    STUCK = "stuck"
    BLOCKED = "blocked"
    LOW_BATTERY = "low_battery"
    RECOVERING = "recovering"
    MAINTENANCE = "maintenance"


class Robot(BaseModel):
    robot_id: str
    name: str
    status: RobotStatus
    battery: float = Field(ge=0, le=100)
    x: float
    y: float
    speed: float = 0
    destination: str
    last_event: str = "normal"
    health: str = "healthy"


class Incident(BaseModel):
    incident_id: str
    robot_id: str
    anomaly: str
    root_cause: str
    severity: str
    recovery_action: str
    status: str
    safety_approved: bool = False
    verification: str = "pending"
