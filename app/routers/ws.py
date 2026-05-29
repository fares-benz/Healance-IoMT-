"""
─── WebSocket Router ────────────────────────────────────────────────────────────
Real-time MQTT → frontend bridge via WebSocket.

How it works:
  1. Frontend connects to  ws://localhost:8000/ws/live
  2. FastAPI accepts the connection and registers it
  3. A background task reads from event_queue (filled by MQTTManager)
  4. Every MQTT event is broadcast as JSON to ALL connected clients
  5. On disconnect, the client is cleanly removed

This pattern (fan-out queue → N WebSocket clients) is simple, low-latency,
and requires zero extra infrastructure (no Redis, no Celery).
─────────────────────────────────────────────────────────────────────────────────
"""

import asyncio
import json
import logging
from typing import Set

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.mqtt.manager import event_queue

logger = logging.getLogger("healance.ws")
router = APIRouter(tags=["⚡ Real-time WebSocket"])

# ── Connection registry ───────────────────────────────────────────────────────
# Keeps track of every open WebSocket so we can broadcast to all of them.
_connections: Set[WebSocket] = set()


@router.websocket("/ws/live")
async def websocket_live(websocket: WebSocket):
    """
    WebSocket endpoint for real-time MQTT event streaming.

    Connect from the frontend with:
        const ws = new WebSocket("ws://localhost:8000/ws/live");
        ws.onmessage = (e) => console.log(JSON.parse(e.data));

    Each message has the shape:
        {
            "type":  "sensor" | "alert" | "panic" | "status",
            "topic": "blinkiot/sensors/sensor_1",
            "data":  { ...payload fields... }
        }
    """
    await websocket.accept()
    _connections.add(websocket)
    client = websocket.client
    logger.info("WS client connected: %s:%s (total=%d)", client.host, client.port, len(_connections))

    try:
        # Send a greeting so the frontend knows the connection is live
        await websocket.send_text(json.dumps({"type": "connected", "message": "Healance real-time stream active"}))

        # Forward queue events to this client until it disconnects
        while True:
            try:
                # Wait for an event with a timeout so we can send periodic pings
                event = await asyncio.wait_for(event_queue.get(), timeout=20.0)
                message = json.dumps(event, default=str)

                # Broadcast to ALL connected clients
                dead: Set[WebSocket] = set()
                for ws in _connections:
                    try:
                        await ws.send_text(message)
                    except Exception:
                        dead.add(ws)

                # Clean up any connections that died silently
                for ws in dead:
                    _connections.discard(ws)

            except asyncio.TimeoutError:
                # Send a keep-alive ping every 20 s to prevent proxy timeouts
                try:
                    await websocket.send_text(json.dumps({"type": "ping"}))
                except Exception:
                    break  # connection is dead

    except WebSocketDisconnect:
        logger.info("WS client disconnected: %s:%s", client.host, client.port)
    except Exception as exc:
        logger.error("WS error for %s:%s — %s", client.host, client.port, exc)
    finally:
        _connections.discard(websocket)
        logger.info("WS connections remaining: %d", len(_connections))


@router.get("/ws/status", summary="Active WebSocket connections")
async def ws_status():
    """Debug endpoint — shows how many clients are currently connected."""
    return {"active_connections": len(_connections)}
