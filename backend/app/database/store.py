import sqlite3
import json
from pathlib import Path
from threading import Lock

DB_PATH = Path(__file__).resolve().parents[3] / "data" / "sentrik.db"
DB_PATH.parent.mkdir(parents=True, exist_ok=True)
_lock = Lock()


def get_connection():
    connection = sqlite3.connect(DB_PATH, timeout=10)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    with _lock, get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS incidents (
                incident_id TEXT PRIMARY KEY,
                robot_id TEXT NOT NULL,
                anomaly TEXT NOT NULL,
                root_cause TEXT NOT NULL,
                severity TEXT NOT NULL,
                recovery_action TEXT NOT NULL,
                status TEXT NOT NULL,
                safety_approved INTEGER NOT NULL,
                verification TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS robot_snapshots (
                robot_id TEXT PRIMARY KEY,
                robot_data TEXT NOT NULL,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)


def save_incident(incident):
    data = incident.model_dump()
    with _lock, get_connection() as connection:
        connection.execute("""
            INSERT OR REPLACE INTO incidents (
                incident_id, robot_id, anomaly, root_cause,
                severity, recovery_action, status,
                safety_approved, verification
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data["incident_id"],
            data["robot_id"],
            data["anomaly"],
            data["root_cause"],
            data["severity"],
            data["recovery_action"],
            data["status"],
            int(data["safety_approved"]),
            data["verification"],
        ))


def get_incidents():
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT * FROM incidents ORDER BY created_at DESC"
        ).fetchall()
        return [dict(row) for row in rows]


def save_robot(robot):
    with _lock, get_connection() as connection:
        connection.execute("""
            INSERT OR REPLACE INTO robot_snapshots
            (robot_id, robot_data, updated_at)
            VALUES (?, ?, CURRENT_TIMESTAMP)
        """, (
            robot.robot_id,
            json.dumps(robot.model_dump(mode="json")),
        ))


def get_robots():
    with get_connection() as connection:
        rows = connection.execute(
            "SELECT robot_id, robot_data FROM robot_snapshots"
        ).fetchall()
        return [
            {"robot_id": row["robot_id"], **json.loads(row["robot_data"])}
            for row in rows
        ]


initialize_database()
