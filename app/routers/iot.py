"""
─── IoT Data Router ────────────────────────────────────────────────────────────
Endpoints: POST /iot/data, POST /iot/data/batch, GET /iot/data
"""

from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime

from app.database import get_db
from app.models.user import User
from app.schemas.sensor_data import (
    SensorDataCreate, SensorDataBatch,
    SensorDataResponse, SensorDataListResponse, SensorDataIngestionResponse,
)
from app.services.auth_service import get_current_user
from app.services.iot_service import (
    create_sensor_reading, create_sensor_readings_batch, get_sensor_history,
)

router = APIRouter()


@router.post(
    "/data",
    response_model=SensorDataIngestionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ingest sensor data",
    description="Receive a single IoT sensor reading from a wearable device.",
)
def ingest_data(
    data: SensorDataCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Ingest a single sensor reading."""
    create_sensor_reading(db, current_user.id, data)
    return SensorDataIngestionResponse(
        message="Sensor data recorded successfully.",
        records_created=1,
        device_id=data.device_id,
    )


@router.post(
    "/data/batch",
    response_model=SensorDataIngestionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Ingest batch sensor data",
    description="Receive multiple IoT sensor readings in a single request.",
)
def ingest_batch(
    data: SensorDataBatch,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Ingest multiple sensor readings at once (max 100 per batch)."""
    count = create_sensor_readings_batch(db, current_user.id, data.readings)
    device_ids = set(r.device_id for r in data.readings)
    return SensorDataIngestionResponse(
        message=f"Batch ingestion successful. {count} records created.",
        records_created=count,
        device_id=", ".join(device_ids),
    )


@router.get(
    "/data",
    response_model=SensorDataListResponse,
    summary="Get sensor data history",
    description="Retrieve paginated historical sensor data with optional filters.",
)
def get_data_history(
    device_id: Optional[str] = Query(None, description="Filter by device ID"),
    start_date: Optional[datetime] = Query(None, description="Start date (ISO format)"),
    end_date: Optional[datetime] = Query(None, description="End date (ISO format)"),
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(50, ge=1, le=200, description="Records per page"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve sensor data history with pagination and filters."""
    total, records = get_sensor_history(
        db, current_user.id, device_id, start_date, end_date, page, page_size,
    )
    return SensorDataListResponse(
        total=total, page=page, page_size=page_size,
        data=[SensorDataResponse.model_validate(r) for r in records],
    )
