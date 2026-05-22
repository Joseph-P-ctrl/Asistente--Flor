from fastapi import APIRouter, WebSocket, WebSocketDisconnect
import asyncio

ws_router = APIRouter()

# Global set of connected websockets
connected_clients = set()

async def broadcast_event(event: dict):
    """Send event to all connected clients."""
    to_remove = set()
    for ws in connected_clients:
        try:
            await ws.send_json(event)
        except Exception:
            to_remove.add(ws)
    for ws in to_remove:
        connected_clients.discard(ws)

@ws_router.websocket("/ws/realtime")
async def realtime_socket(websocket: WebSocket):
    await websocket.accept()
    connected_clients.add(websocket)
    try:
        while True:
            message = await websocket.receive_text()
            await websocket.send_text(f"Flor de Maria AI received: {message}")
    except WebSocketDisconnect:
        connected_clients.discard(websocket)
        return
