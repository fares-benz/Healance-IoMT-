"""
─── MQTT Module ─────────────────────────────────────────────────────────────────
Public API for the mqtt package.
Import everything you need from here, not from sub-modules directly.
─────────────────────────────────────────────────────────────────────────────────
"""

from app.mqtt.manager import MQTTManager, event_queue, get_mqtt_manager, mqtt_manager

__all__ = [
    "MQTTManager",
    "event_queue",
    "get_mqtt_manager",
    "mqtt_manager",
]
