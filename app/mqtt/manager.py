"""
─── MQTT Manager ────────────────────────────────────────────────────────────────
Business logic layer for MQTT.

Responsibilities:
  • Parse and validate incoming payloads (via Pydantic schemas)
  • Route messages by topic pattern to the correct handler
  • Push validated events into an asyncio.Queue for WebSocket broadcast
  • Persist sensor readings to the database (structured, ready for DB hook)
  • Provide a clean API for FastAPI startup/shutdown
─────────────────────────────────────────────────────────────────────────────────
"""

import asyncio
import json
import logging
from typing import Optional

from pydantic import ValidationError

from app.mqtt.client import MQTTClient
from app.mqtt.schemas import AlertPayload, DeviceStatusPayload, PanicPayload, SensorPayload

logger = logging.getLogger("healance.mqtt.manager")


# ── Global asyncio event queue ────────────────────────────────────────────────
# This queue bridges paho's background thread → FastAPI's async world.
# WebSocket connections (ws.py) await items from this queue.
# maxsize=200 — drops oldest if consumers are too slow (backpressure).
event_queue: asyncio.Queue = asyncio.Queue(maxsize=200)


class MQTTManager:
    """
    Orchestrates the full MQTT lifecycle.

    Usage (called from main.py):
        manager = MQTTManager()
        manager.start()   # on startup
        manager.stop()    # on shutdown
    """

    def __init__(self):
        self._client = MQTTClient(on_message_callback=self._dispatch)

    # ── Lifecycle ─────────────────────────────────────────────────────────────

    def start(self) -> None:
        self._client.start()
        logger.info("MQTTManager started.")

    def stop(self) -> None:
        self._client.stop()
        logger.info("MQTTManager stopped.")

    def publish(self, topic: str, payload: dict) -> None:
        """Publish a JSON dict from FastAPI to a device topic."""
        self._client.publish(topic, json.dumps(payload))

    # ── Message dispatcher ────────────────────────────────────────────────────

    def _dispatch(self, topic: str, raw: bytes) -> None:
        """
        Called by MQTTClient from paho's I/O thread.

        Route messages by topic segment and validate their payload.
        Keep this method fast — no blocking I/O here.
        """
        try:
            data = json.loads(raw.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            logger.warning("Non-JSON payload on topic '%s': %s", topic, exc)
            return

        # Topic structure: blinkiot/<type>/<device_id>
        segments = topic.strip("/").split("/")
        msg_type = segments[1] if len(segments) > 1 else "unknown"

        handlers = {
            "sensors": self._handle_sensor,
            "alerts":  self._handle_alert,
            "panic":   self._handle_panic,
            "status":  self._handle_status,
        }

        handler = handlers.get(msg_type)
        if handler:
            handler(topic, data)
        else:
            logger.debug("Unhandled topic type '%s' on topic '%s'", msg_type, topic)

    # ── Handlers ──────────────────────────────────────────────────────────────

    def _handle_sensor(self, topic: str, data: dict) -> None:
        try:
            payload = SensorPayload(**data)
        except ValidationError as exc:
            logger.warning("Invalid SensorPayload on '%s': %s", topic, exc)
            return

        logger.info(
            "SENSOR | device=%s | hr=%.1f | spo2=%.1f | temp=%.1f",
            payload.device_id,
            payload.heart_rate or 0,
            payload.spo2 or 0,
            payload.temperature or 0,
        )

        # ── DB persistence hook ───────────────────────────────────────────────
        # TODO: uncomment when ready to persist to SQLAlchemy / Supabase
        #
        # from app.database import SessionLocal
        # from app.models.sensor_data import SensorData
        # db = SessionLocal()
        # try:
        #     record = SensorData(
        #         device_id=payload.device_id,
        #         heart_rate=payload.heart_rate,
        #         spo2=payload.spo2,
        #         temperature=payload.temperature,
        #         activity=payload.activity,
        #         recorded_at=payload.timestamp,
        #     )
        #     db.add(record)
        #     db.commit()
        # finally:
        #     db.close()

        self._push_to_queue({
            "type": "sensor",
            "topic": topic,
            "data": payload.model_dump(mode="json"),
        })

    def _handle_alert(self, topic: str, data: dict) -> None:
        try:
            payload = AlertPayload(**data)
        except ValidationError as exc:
            logger.warning("Invalid AlertPayload on '%s': %s", topic, exc)
            return

        logger.warning(
            "ALERT  | device=%s | type=%s | severity=%s | msg=%s",
            payload.device_id,
            payload.alert_type,
            payload.severity,
            payload.message,
        )
        self._push_to_queue({
            "type": "alert",
            "topic": topic,
            "data": payload.model_dump(mode="json"),
        })

    def _handle_panic(self, topic: str, data: dict) -> None:
        try:
            payload = PanicPayload(**data)
        except ValidationError as exc:
            logger.warning("Invalid PanicPayload on '%s': %s", topic, exc)
            return

        logger.critical(
            "PANIC  | device=%s | lat=%s | lon=%s",
            payload.device_id,
            payload.latitude,
            payload.longitude,
        )
        self._push_to_queue({
            "type": "panic",
            "topic": topic,
            "data": payload.model_dump(mode="json"),
        })

    def _handle_status(self, topic: str, data: dict) -> None:
        try:
            payload = DeviceStatusPayload(**data)
        except ValidationError as exc:
            logger.warning("Invalid DeviceStatusPayload on '%s': %s", topic, exc)
            return

        logger.info(
            "STATUS | device=%s | battery=%s%% | online=%s",
            payload.device_id,
            payload.battery_pct,
            payload.online,
        )
        self._push_to_queue({
            "type": "status",
            "topic": topic,
            "data": payload.model_dump(mode="json"),
        })

    # ── Queue helper ──────────────────────────────────────────────────────────

    def _push_to_queue(self, event: dict) -> None:
        """
        Thread-safe push from paho's I/O thread into the asyncio queue.

        asyncio.Queue is NOT thread-safe for put() from a non-async thread.
        We use call_soon_threadsafe() to schedule the put_nowait() on the
        correct event loop — the one uvicorn is running on.
        """
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                loop.call_soon_threadsafe(event_queue.put_nowait, event)
            else:
                logger.debug("Event loop not running; MQTT event discarded: %s", event.get("type"))
        except RuntimeError:
            logger.debug("No event loop found; MQTT event discarded.")


# ── Singleton ─────────────────────────────────────────────────────────────────
# One instance shared across the entire app lifetime.
mqtt_manager: Optional[MQTTManager] = None


def get_mqtt_manager() -> Optional[MQTTManager]:
    return mqtt_manager
