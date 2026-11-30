from app.schemas.robot import Robot, RobotStatus
from app.database.store import get_robots


class FleetSimulator:
    def __init__(self):
        self.robots = {
            f"RB-{i:03d}": Robot(
                robot_id=f"RB-{i:03d}",
                name=f"Warehouse Robot {i}",
                status=RobotStatus.IDLE if i % 3 == 0 else RobotStatus.MOVING,
                battery=85 - (i * 3),
                x=float(i * 4),
                y=float((i % 3) * 5),
                speed=1.2 if i % 3 else 0,
                destination=f"ZONE-{(i % 4) + 1}",
            )
            for i in range(1, 11)
        }

        # Default demo incidents.
        self.robots["RB-002"].status = RobotStatus.STUCK
        self.robots["RB-002"].last_event = "navigation_timeout"
        self.robots["RB-002"].health = "warning"

        self.robots["RB-005"].status = RobotStatus.BLOCKED
        self.robots["RB-005"].last_event = "route_obstructed"
        self.robots["RB-005"].health = "warning"

        self.robots["RB-008"].status = RobotStatus.LOW_BATTERY
        self.robots["RB-008"].battery = 12
        self.robots["RB-008"].last_event = "battery_critical"
        self.robots["RB-008"].health = "critical"

        # Restore previously saved robot snapshots.
        for saved_robot in get_robots():
            try:
                robot = Robot.model_validate(saved_robot)
                if robot.robot_id in self.robots:
                    self.robots[robot.robot_id] = robot
            except (KeyError, ValueError, TypeError):
                continue

    def get_all(self):
        return list(self.robots.values())

    def get_robot(self, robot_id: str):
        return self.robots.get(robot_id)

    def update_robot(self, robot_id: str, **changes):
        robot = self.robots.get(robot_id)
        if robot is None:
            return None

        updated = robot.model_copy(update=changes)
        self.robots[robot_id] = updated
        return updated

    def summary(self):
        robots = self.get_all()
        return {
            "total": len(robots),
            "active": sum(r.status == RobotStatus.MOVING for r in robots),
            "idle": sum(r.status == RobotStatus.IDLE for r in robots),
            "incidents": sum(
                r.status in {
                    RobotStatus.STUCK,
                    RobotStatus.BLOCKED,
                    RobotStatus.LOW_BATTERY,
                }
                for r in robots
            ),
            "average_battery": round(
                sum(r.battery for r in robots) / len(robots), 1
            ),
        }


fleet = FleetSimulator()
