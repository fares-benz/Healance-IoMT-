"""
─── Sensor Data Schemas ────────────────────────────────────────────────────────
Pydantic models for IoT data ingestion and retrieval.
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum
from pydantic_settings import BaseSettings
from typing import Optional, List
from datetime import datetime
from enum import Enum


# ── Activity level enum ───────────────────────────────────────────────────────
class ActivityLevel(str, Enum):
    LOW = "Low"
    MODERATE = "Moderate"
    HIGH = "High"


# ═══════════════════════════════════════════════════════════════════════════════
#  Request schemas
# ═══════════════════════════════════════════════════════════════════════════════

class SensorDataCreate(BaseModel):
    """POST /iot/data — ingest a single sensor reading."""
    device_id: str = Field(..., min_length=1, max_length=50, examples=["SHG-2024-001"])
    heart_rate: Optional[float] = Field(None, ge=0, le=300, examples=[72.0])
    temperature: Optional[float] = Field(None, ge=30.0, le=45.0, examples=[36.6])
    spo2: Optional[float] = Field(None, ge=0, le=100, examples=[98.0])
    humidity: Optional[float] = Field(None, ge=0, le=100, examples=[45.0])
    activity: Optional[ActivityLevel] = Field(None, examples=["Moderate"])
    latitude: Optional[float] = Field(None, ge=-90, le=90, examples=[36.7525])
    longitude: Optional[float] = Field(None, ge=-180, le=180, examples=[3.0420])
    recorded_at: datetime = Field(..., examples=["2024-12-15T14:30:00Z"])


class SensorDataBatch(BaseModel):
    """POST /iot/data/batch — ingest multiple readings at once."""
    readings: List[SensorDataCreate] = Field(..., min_length=1, max_length=100)


# ═══════════════════════════════════════════════════════════════════════════════
#  Response schemas
# ═══════════════════════════════════════════════════════════════════════════════

class SensorDataResponse(BaseModel):
    """Single sensor data point in API responses."""
    id: int
    user_id: str
    device_id: str
    heart_rate: Optional[float] = None
    temperature: Optional[float] = None
    spo2: Optional[float] = None
    humidity: Optional[float] = None
    activity: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    recorded_at: datetime
    received_at: datetime

    model_config = {"from_attributes": True}


class SensorDataListResponse(BaseModel):
    """Paginated list of sensor data."""
    total: int
    page: int
    page_size: int
    data: List[SensorDataResponse]


class SensorDataIngestionResponse(BaseModel):
    """Response after successful data ingestion."""
    message: str
    records_created: int
    device_id: str
