"""
─── MQTT Core Client ────────────────────────────────────────────────────────────
Raw paho-mqtt v2 client wrapper.
Responsible ONLY for transport: connect, disconnect, subscribe, callbacks.
All business logic lives in manager.py.
─────────────────────────────────────────────────────────────────────────────────
"""

import logging
import uuid
from typing import Callable, Optional

import paho.mqtt.client as mqtt

from app.config import settings

logger = logging.getLogger("healance.mqtt.client")


class MQTTClient:
    """
    Thin wrapper around paho-mqtt v2.

    Design decisions
    ─────────────────
    • CallbackAPIVersion.VERSION2 — opts into the new signatures that were made
      mandatory in paho-mqtt 2.0.  The old 4-arg on_connect silently never fired
      under v2; this is the #1 source of "my callbacks never run" bugs.

    • loop_start() + background thread — non-blocking; lets FastAPI / uvicorn's
      asyncio event loop run freely on the main thread.

    • reconnect_delay_set() — built-in exponential back-off (1 s → 60 s).
      No manual reconnect loop needed.

    • on_message is injected from outside (manager.py) so this class stays
      transport-only and is trivially unit-testable.
    """

    def __init__(self, on_message_callback: Optional[Callable] = None):
        self._on_message_cb = on_message_callback
        self._client: Optional[mqtt.Client] = None

    # ── Public lifecycle ──────────────────────────────────────────────────────

    def start(self) -> None:
        """Build client, connect, and start the background I/O loop."""
        self._client = self._build_client()
        logger.info(
            "Connecting to MQTT broker %s:%s (topic=%s)",
            settings.MQTT_BROKER,
            settings.MQTT_PORT,
            settings.MQTT_TOPIC_BASE,
        )
        try:
            self._client.connect(
                settings.MQTT_BROKER,
                settings.MQTT_PORT,
                keepalive=settings.MQTT_KEEPALIVE,
            )
        except Exception as exc:
            # Don't crash the FastAPI startup — MQTT is non-critical for REST routes.
            # The loop_start() below will keep retrying automatically.
            logger.error("Initial MQTT connect failed (%s). Will retry in background.", exc)

        self._client.loop_start()
        logger.debug("MQTT background I/O loop started.")

    def stop(self) -> None:
        """Gracefully disconnect and kill the background loop."""
        if self._client is None:
            return
        logger.info("Stopping MQTT client...")
        self._client.loop_stop()
        self._client.disconnect()
        self._client = None
        logger.info("MQTT client stopped.")

    def publish(self, topic: str, payload: str, qos: int = 1) -> None:
        """Send a message to a topic (fire-and-forget from FastAPI routers)."""
        if self._client is None:
            logger.warning("publish() called but MQTT client is not running.")
            return
        result = self._client.publish(topic, payload, qos=qos)
        if result.rc != mqtt.MQTT_ERR_SUCCESS:
            logger.error("Publish to %s failed (rc=%s)", topic, result.rc)

    # ── Private: build & configure the paho client ────────────────────────────

    def _build_client(self) -> mqtt.Client:
        client_id = f"{settings.MQTT_CLIENT_ID_PREFIX}-{uuid.uuid4().hex[:8]}"
        client = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
            client_id=client_id,
            clean_session=True,
        )

        # Optional credentials (set MQTT_USERNAME / MQTT_PASSWORD in .env)
        if settings.MQTT_USERNAME:
            client.username_pw_set(settings.MQTT_USERNAME, settings.MQTT_PASSWORD)

        # Optional TLS (set MQTT_USE_TLS=true in .env for production)
        if settings.MQTT_USE_TLS:
            client.tls_set()  # uses system CA store; pass ca_certs= for custom CA
            logger.info("MQTT TLS enabled.")

        # Auto-reconnect with exponential back-off
        client.reconnect_delay_set(min_delay=1, max_delay=60)

        # Wire callbacks
        client.on_connect    = self._on_connect
        client.on_disconnect = self._on_disconnect
        client.on_message    = self._on_message
        client.on_subscribe  = self._on_subscribe

        return client

    # ── paho-mqtt v2 callbacks ────────────────────────────────────────────────
    # All have 5 positional args: client, userdata, flags/mid, reason_code, properties

    def _on_connect(self, client, userdata, connect_flags, reason_code, properties):
        if reason_code == 0:
            logger.info(
                "MQTT connected (broker=%s, client_id=%s)",
                settings.MQTT_BROKER,
                client._client_id,
            )
            # Subscribe ONLY inside on_connect so it re-subscribes automatically
            # after every reconnect — critical for reliability.
            client.subscribe(settings.MQTT_TOPIC_BASE, qos=1)
        else:
            logger.error("MQTT connection refused — reason_code=%s", reason_code)

    def _on_disconnect(self, client, userdata, disconnect_flags, reason_code, properties):
        if reason_code == 0:
            logger.info("MQTT disconnected cleanly.")
        else:
            logger.warning(
                "MQTT unexpected disconnect (reason_code=%s). Auto-reconnect active.",
                reason_code,
            )

    def _on_message(self, client, userdata, msg: mqtt.MQTTMessage):
        logger.debug("MQTT RX | topic=%s | len=%d bytes", msg.topic, len(msg.payload))
        if self._on_message_cb is not None:
            # Hand off to manager.py — never do heavy processing here because
            # this runs inside paho's I/O thread.
            self._on_message_cb(msg.topic, msg.payload)

    def _on_subscribe(self, client, userdata, mid, reason_codes, properties):
        granted = [str(rc) for rc in reason_codes if rc < 128]
        refused  = [str(rc) for rc in reason_codes if rc >= 128]
        if granted:
            logger.info("Subscribed to %s (granted QoS: %s)", settings.MQTT_TOPIC_BASE, granted)
        if refused:
            logger.error("Subscription refused for some topics: %s", refused)
