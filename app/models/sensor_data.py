"""
─── Sensor Data Model ──────────────────────────────────────────────────────────
SQLAlchemy ORM model for the `sensor_data` table.
Stores IoT readings from health-monitoring wearables.
"""

from sqlalchemy import Column, String, Float, DateTime, Integer, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime, timezone

from app.database import Base


class SensorData(Base):
    """
    IoT sensor reading — maps to the `sensor_data` table.

    Each row represents a single data point from a wearable device,
    including physiological metrics and device metadata.

    Fields:
        id          – Auto-increment primary key
        user_id     – FK → users.id (who the data belongs to)
        device_id   – Hardware identifier of the IoT device
        heart_rate  – Beats per minute (bpm)
        temperature – Body temperature in °C
        spo2        – Blood oxygen saturation (%)
        humidity    – Ambient humidity (%)
        activity    – Activity level label (Low / Moderate / High)
        latitude    – GPS latitude (optional)
        longitude   – GPS longitude (optional)
        recorded_at – When the sensor captured this reading
        received_at – When the server received it
    """
    __tablename__ = "sensor_data"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False, index=True)
    device_id = Column(String(50), nullable=False, index=True)

    # ── Physiological metrics ─────────────────────────────────────────────────
    heart_rate = Column(Float, nullable=True)   # bpm
    temperature = Column(Float, nullable=True)  # °C
    spo2 = Column(Float, nullable=True)         # %
    humidity = Column(Float, nullable=True)      # % (ambient)

    # ── Activity & location ───────────────────────────────────────────────────
    activity = Column(String(20), nullable=True)  # Low / Moderate / High
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)

    # ── Timestamps ────────────────────────────────────────────────────────────
    recorded_at = Column(DateTime, nullable=False)
    received_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    # ── Relationships ─────────────────────────────────────────────────────────
    user = relationship("User", back_populates="sensor_data")

    def __repr__(self):
        return (
            f"<SensorData device={self.device_id} "
            f"hr={self.heart_rate} temp={self.temperature} "
            f"at {self.recorded_at}>"
        )
