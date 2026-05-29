"""
AI Insights Service — Analyzes IoT data and produces health insights.
"""

from datetime import datetime, timezone
from typing import List, Optional
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.models.sensor_data import SensorData
from app.config import settings
from app.schemas.ai_stats import HealthInsight, HealthStatus, AIInsightsResponse

STATUS_CONFIG = {
    "normal":  {"label": "Normal",  "color": "#10b981", "description": "All vitals are within healthy ranges."},
    "stress":  {"label": "Stress",  "color": "#f59e0b", "description": "Elevated stress indicators detected."},
    "fatigue": {"label": "Fatigue", "color": "#f97316", "description": "Signs of fatigue detected. Rest recommended."},
    "danger":  {"label": "Danger",  "color": "#ef4444", "description": "Critical vital signs. Seek medical attention."},
}


def determine_health_status(avg_hr, avg_temp, latest_activity):
    if avg_hr and avg_hr > settings.HR_DANGER_THRESHOLD:
        return "danger"
    if avg_temp and avg_temp > settings.TEMP_DANGER_THRESHOLD:
        return "danger"
    if avg_hr and avg_hr > settings.HR_STRESS_THRESHOLD:
        return "stress"
    if avg_temp and avg_temp > settings.TEMP_STRESS_THRESHOLD:
        return "stress"
    if avg_hr and avg_hr < settings.HR_FATIGUE_THRESHOLD:
        return "fatigue"
    if latest_activity == "Low":
        return "fatigue"
    return "normal"


def generate_insights(status, avg_hr, avg_temp, avg_spo2, count):
    insights = []
    iid = 1
    if status == "normal":
        insights.append(HealthInsight(id=iid, type="info", icon="🧠", text="Your resting heart rate is within the healthy range.", severity="low", metric="heart_rate"))
        iid += 1
        insights.append(HealthInsight(id=iid, type="success", icon="🏃", text="Great job! Your activity level today is excellent.", severity="low", metric="activity"))
        iid += 1
    elif status == "stress":
        insights.append(HealthInsight(id=iid, type="warning", icon="⚡", text="Elevated stress detected — consider a breathing exercise.", severity="medium", metric="heart_rate"))
        iid += 1
        if avg_temp and avg_temp > settings.TEMP_STRESS_THRESHOLD:
            insights.append(HealthInsight(id=iid, type="info", icon="🌡️", text="Body temperature slightly elevated — monitor closely.", severity="medium", metric="temperature"))
            iid += 1
    elif status == "fatigue":
        insights.append(HealthInsight(id=iid, type="warning", icon="💤", text="Fatigue indicators present — 20-minute rest recommended.", severity="medium", metric="activity"))
        iid += 1
    elif status == "danger":
        insights.append(HealthInsight(id=iid, type="danger", icon="🚨", text="Heart rate anomaly detected. Rest immediately.", severity="critical", metric="heart_rate"))
        iid += 1

    insights.append(HealthInsight(id=iid, type="info", icon="💧", text="Stay hydrated! Activity suggests increased water intake.", severity="low", metric=None))
    iid += 1

    if avg_spo2 and avg_spo2 < 95:
        insights.append(HealthInsight(id=iid, type="warning", icon="🫁", text=f"SpO2 low ({avg_spo2:.0f}%). Practice deep breathing.", severity="high", metric="spo2"))
        iid += 1

    if count > 50:
        insights.append(HealthInsight(id=iid, type="info", icon="📊", text=f"Analysis based on {count} data points — high confidence.", severity="low", metric=None))

    return insights[:6]


def get_ai_insights(db: Session, user_id: str) -> AIInsightsResponse:
    readings = (
        db.query(SensorData)
        .filter(SensorData.user_id == user_id)
        .order_by(desc(SensorData.recorded_at))
        .limit(100)
        .all()
    )

    if not readings:
        return AIInsightsResponse(
            health_status=HealthStatus(
                status="normal",
                label="No Data",
                color="#6b7280",
                description="No sensor data yet. Connect your device.",
            ),
            insights=[HealthInsight(id=1, type="info", icon="📡", text="Connect your IoT device to start.", severity="low", metric=None)],
            latest_vitals={},
            analyzed_at=datetime.now(timezone.utc),
            data_points_analyzed=0,
        )

    hr_vals   = [r.heart_rate  for r in readings if r.heart_rate]
    temp_vals = [r.temperature for r in readings if r.temperature]
    spo2_vals = [r.spo2        for r in readings if r.spo2]

    avg_hr   = sum(hr_vals)   / len(hr_vals)   if hr_vals   else None
    avg_temp = sum(temp_vals) / len(temp_vals) if temp_vals else None
    avg_spo2 = sum(spo2_vals) / len(spo2_vals) if spo2_vals else None

    status = determine_health_status(avg_hr, avg_temp, readings[0].activity)
    sc = STATUS_CONFIG[status]
    insights = generate_insights(status, avg_hr, avg_temp, avg_spo2, len(readings))

    latest = readings[0]
    return AIInsightsResponse(
        health_status=HealthStatus(
            status=status,
            label=sc["label"],
            color=sc["color"],
            description=sc["description"],
        ),
        insights=insights,
        latest_vitals={
            "heart_rate":  latest.heart_rate,
            "temperature": latest.temperature,
            "spo2":        latest.spo2,
            "humidity":    latest.humidity,
            "activity":    latest.activity,
            "recorded_at": latest.recorded_at.isoformat() if latest.recorded_at else None,
        },
        analyzed_at=datetime.now(timezone.utc),
        data_points_analyzed=len(readings),
    )