"""
─── IoT Data Service ───────────────────────────────────────────────────────────
Business logic for ingesting, storing, and querying IoT sensor data.
"""

from datetime import datetime, timezone
from typing import Optional, List
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.models.sensor_data import SensorData
from app.schemas.sensor_data import SensorDataCreate


def create_sensor_reading(
    db: Session,
    user_id: str,
    data: SensorDataCreate,
) -> SensorData:
    """
    Store a single sensor reading in the database.

    Args:
        db: Database session
        user_id: ID of the authenticated user
        data: Validated sensor data from the request

    Returns:
        The created SensorData record
    """
    reading = SensorData(
        user_id=user_id,
        device_id=data.device_id,
        heart_rate=data.heart_rate,
        temperature=data.temperature,
        spo2=data.spo2,
        humidity=data.humidity,
        activity=data.activity.value if data.activity else None,
        latitude=data.latitude,
        longitude=data.longitude,
        recorded_at=data.recorded_at,
        received_at=datetime.now(timezone.utc),
    )
    db.add(reading)
    db.commit()
    db.refresh(reading)
    return reading


def create_sensor_readings_batch(
    db: Session,
    user_id: str,
    readings: List[SensorDataCreate],
) -> int:
    """
    Store multiple sensor readings in a single transaction.

    Args:
        db: Database session
        user_id: ID of the authenticated user
        readings: List of validated sensor readings

    Returns:
        Number of records created
    """
    records = []
    for data in readings:
        record = SensorData(
            user_id=user_id,
            device_id=data.device_id,
            heart_rate=data.heart_rate,
            temperature=data.temperature,
            spo2=data.spo2,
            humidity=data.humidity,
            activity=data.activity.value if data.activity else None,
            latitude=data.latitude,
            longitude=data.longitude,
            recorded_at=data.recorded_at,
            received_at=datetime.now(timezone.utc),
        )
        records.append(record)

    db.add_all(records)
    db.commit()
    return len(records)


def get_sensor_history(
    db: Session,
    user_id: str,
    device_id: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    page: int = 1,
    page_size: int = 50,
) -> tuple:
    """
    Query sensor data history with optional filters and pagination.

    Args:
        db: Database session
        user_id: ID of the authenticated user
        device_id: Filter by specific device (optional)
        start_date: Filter readings after this date (optional)
        end_date: Filter readings before this date (optional)
        page: Page number (1-indexed)
        page_size: Records per page

    Returns:
        Tuple of (total_count, list_of_records)
    """
    query = db.query(SensorData).filter(SensorData.user_id == user_id)

    # Apply optional filters
    if device_id:
        query = query.filter(SensorData.device_id == device_id)
    if start_date:
        query = query.filter(SensorData.recorded_at >= start_date)
    if end_date:
        query = query.filter(SensorData.recorded_at <= end_date)

    # Get total count before pagination
    total = query.count()

    # Apply pagination and ordering
    records = (
        query
        .order_by(desc(SensorData.recorded_at))
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return total, records


def get_latest_readings(
    db: Session,
    user_id: str,
    limit: int = 100,
) -> List[SensorData]:
    """
    Get the most recent sensor readings for a user.

    Args:
        db: Database session
        user_id: ID of the authenticated user
        limit: Maximum number of readings to return

    Returns:
        List of SensorData records, newest first
    """
    return (
        db.query(SensorData)
        .filter(SensorData.user_id == user_id)
        .order_by(desc(SensorData.recorded_at))
        .limit(limit)
        .all()
    )
