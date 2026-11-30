import asyncio
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.simulation.fleet_simulator import fleet

ws_router = APIRouter()


@ws_router.websocket("/ws/fleet")
async def fleet_telemetry(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            robots = fleet.get_all()
            await websocket.send_json({
                "type": "fleet_telemetry",
                "summary": fleet.summary(),
                "robots": [
                    robot.model_dump(mode="json") for robot in robots
                ],
            })
            await asyncio.sleep(2)
    except WebSocketDisconnect:
        pass
