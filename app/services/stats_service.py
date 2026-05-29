"""
Stats Service — Aggregated dashboard statistics.
"""

from datetime import datetime, timezone
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.models.sensor_data import SensorData
from app.schemas.ai_stats import VitalStats, DailyStat, StatsOverviewResponse


def _compute_trend(values: list) -> str:
    if len(values) < 5:
        return "stable"
    first_half  = sum(values[:len(values)//2]) / (len(values)//2)
    second_half = sum(values[len(values)//2:]) / (len(values) - len(values)//2)
    diff = second_half - first_half
    if abs(diff) < 1:
        return "stable"
    return "rising" if diff > 0 else "falling"


def get_stats_overview(db: Session, user_id: str) -> StatsOverviewResponse:
    readings = (
        db.query(SensorData)
        .filter(SensorData.user_id == user_id)
        .order_by(desc(SensorData.recorded_at))
        .limit(500)
        .all()
    )

    if not readings:
        return StatsOverviewResponse(
            heart_rate=VitalStats(unit="bpm"),
            temperature=VitalStats(unit="°C"),
            spo2=VitalStats(unit="%"),
            total_readings=0, active_devices=0, days_tracked=0,
            daily_breakdown=[], last_updated=datetime.now(timezone.utc),
        )

    hr_vals   = [r.heart_rate  for r in readings if r.heart_rate  is not None]
    temp_vals = [r.temperature for r in readings if r.temperature is not None]
    spo2_vals = [r.spo2        for r in readings if r.spo2        is not None]

    heart_rate = VitalStats(
        current=hr_vals[0] if hr_vals else None,
        average=round(sum(hr_vals)/len(hr_vals), 1) if hr_vals else None,
        minimum=round(min(hr_vals), 1) if hr_vals else None,
        maximum=round(max(hr_vals), 1) if hr_vals else None,
        trend=_compute_trend(hr_vals), unit="bpm",
    )
    temperature = VitalStats(
        current=temp_vals[0] if temp_vals else None,
        average=round(sum(temp_vals)/len(temp_vals), 1) if temp_vals else None,
        minimum=round(min(temp_vals), 1) if temp_vals else None,
        maximum=round(max(temp_vals), 1) if temp_vals else None,
        trend=_compute_trend(temp_vals), unit="°C",
    )
    spo2 = VitalStats(
        current=spo2_vals[0] if spo2_vals else None,
        average=round(sum(spo2_vals)/len(spo2_vals), 1) if spo2_vals else None,
        minimum=round(min(spo2_vals), 1) if spo2_vals else None,
        maximum=round(max(spo2_vals), 1) if spo2_vals else None,
        trend=_compute_trend(spo2_vals), unit="%",
    )

    devices = set(r.device_id for r in readings)
    dates   = set(r.recorded_at.date() for r in readings if r.recorded_at)

    daily_map = {}
    for r in readings:
        day = r.recorded_at.strftime("%Y-%m-%d") if r.recorded_at else "unknown"
        if day not in daily_map:
            daily_map[day] = {"hrs": [], "temps": [], "spo2s": [], "count": 0}
        if r.heart_rate:  daily_map[day]["hrs"].append(r.heart_rate)
        if r.temperature: daily_map[day]["temps"].append(r.temperature)
        if r.spo2:        daily_map[day]["spo2s"].append(r.spo2)
        daily_map[day]["count"] += 1

    daily_breakdown = []
    for date_str in sorted(daily_map.keys())[-7:]:
        d = daily_map[date_str]
        daily_breakdown.append(DailyStat(
            date=date_str,
            avg_heart_rate=round(sum(d["hrs"])/len(d["hrs"]), 1)     if d["hrs"]   else None,
            max_heart_rate=round(max(d["hrs"]), 1)                    if d["hrs"]   else None,
            min_heart_rate=round(min(d["hrs"]), 1)                    if d["hrs"]   else None,
            avg_temperature=round(sum(d["temps"])/len(d["temps"]), 1) if d["temps"] else None,
            avg_spo2=round(sum(d["spo2s"])/len(d["spo2s"]), 1)       if d["spo2s"] else None,
            readings_count=d["count"],
        ))

    total = db.query(SensorData).filter(SensorData.user_id == user_id).count()

    return StatsOverviewResponse(
        heart_rate=heart_rate, temperature=temperature, spo2=spo2,
        total_readings=total, active_devices=len(devices), days_tracked=len(dates),
        daily_breakdown=daily_breakdown, last_updated=datetime.now(timezone.utc),
    )