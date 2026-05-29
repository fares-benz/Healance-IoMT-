"""
─── MQTT Payload Schemas ────────────────────────────────────────────────────────
Pydantic v2 models for validating and typing every MQTT message the platform
can receive from IoT devices.

Adding a new sensor type:  just add a new model and register it in
MQTTMessageRouter (manager.py).
─────────────────────────────────────────────────────────────────────────────────
"""

from datetime import datetime, timezone
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator


# ── Base ──────────────────────────────────────────────────────────────────────

class MQTTBasePayload(BaseModel):
    """Fields present in every sensor message."""
    device_id: str = Field(..., description="Unique identifier of the IoT device")
    timestamp: Optional[datetime] = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="ISO-8601 timestamp; defaults to server time if omitted by device",
    )


# ── Sensor readings ───────────────────────────────────────────────────────────

class SensorPayload(MQTTBasePayload):
    """
    Standard physiological reading from a wearable bracelet.

    Topic pattern: blinkiot/sensors/<device_id>
    Example:
        {
            "device_id": "sensor_1",
            "heart_rate": 78,
            "spo2": 98.2,
            "temperature": 36.7,
            "activity": "Moderate"
        }
    """
    heart_rate: Optional[float] = Field(None, ge=20, le=300, description="Heart rate (BPM)")
    spo2: Optional[float] = Field(None, ge=70, le=100, description="Blood oxygen saturation (%)")
    temperature: Optional[float] = Field(None, ge=30, le=45, description="Body temperature (°C)")
    activity: Optional[Literal["Low", "Moderate", "High"]] = None

    @field_validator("heart_rate", "spo2", "temperature", mode="before")
    @classmethod
    def round_floats(cls, v):
        return round(float(v), 2) if v is not None else None


# ── Alert / anomaly ───────────────────────────────────────────────────────────

class AlertPayload(MQTTBasePayload):
    """
    Critical alert published by the device or edge AI.

    Topic pattern: blinkiot/alerts/<device_id>
    Example:
        {
            "device_id": "sensor_1",
            "alert_type": "tachycardia",
            "severity": "critical",
            "message": "Heart rate exceeded 140 BPM"
        }
    """
    alert_type: str = Field(..., description="Type of alert (e.g. tachycardia, panic)")
    severity: Literal["info", "warning", "critical"] = "warning"
    message: Optional[str] = None


# ── Panic button ──────────────────────────────────────────────────────────────

class PanicPayload(MQTTBasePayload):
    """
    Panic button press — highest priority event.

    Topic pattern: blinkiot/panic/<device_id>
    Example:
        {"device_id": "sensor_1", "pressed": true}
    """
    pressed: bool = True
    latitude: Optional[float] = None
    longitude: Optional[float] = None


# ── Device status ─────────────────────────────────────────────────────────────

class DeviceStatusPayload(MQTTBasePayload):
    """
    Periodic heartbeat / status from the ESP32.

    Topic pattern: blinkiot/status/<device_id>
    """
    battery_pct: Optional[int] = Field(None, ge=0, le=100)
    firmware: Optional[str] = None
    rssi: Optional[int] = None   # WiFi signal strength (dBm)
    online: bool = True
