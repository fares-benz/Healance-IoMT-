"""
─── AI & Stats Schemas ─────────────────────────────────────────────────────────
Pydantic models for AI insights and dashboard statistics responses.
"""

from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


# ═══════════════════════════════════════════════════════════════════════════════
#  AI Insights
# ═══════════════════════════════════════════════════════════════════════════════

class HealthInsight(BaseModel):
    """A single AI-generated health insight."""
    id: int
    type: str = Field(..., examples=["warning"])       # info / warning / success / danger
    icon: str = Field(..., examples=["⚡"])
    text: str = Field(..., examples=["Elevated stress detected."])
    severity: str = Field(..., examples=["medium"])     # low / medium / high / critical
    metric: Optional[str] = None                        # heart_rate / temperature / spo2 / activity


class HealthStatus(BaseModel):
    """Overall health status assessment."""
    status: str = Field(..., examples=["normal"])       # normal / stress / fatigue / danger
    label: str = Field(..., examples=["Normal"])
    color: str = Field(..., examples=["#10b981"])
    description: str


class AIInsightsResponse(BaseModel):
    """Response from /ai/insights endpoint."""
    health_status: HealthStatus
    insights: List[HealthInsight]
    latest_vitals: dict
    analyzed_at: datetime
    data_points_analyzed: int


# ═══════════════════════════════════════════════════════════════════════════════
#  Dashboard Statistics
# ═══════════════════════════════════════════════════════════════════════════════

class VitalStats(BaseModel):
    """Aggregated statistics for a single vital sign."""
    current: Optional[float] = None
    average: Optional[float] = None
    minimum: Optional[float] = None
    maximum: Optional[float] = None
    trend: str = "stable"           # rising / falling / stable
    unit: str = ""


class DailyStat(BaseModel):
    """Summary stats for a single day."""
    date: str
    avg_heart_rate: Optional[float] = None
    max_heart_rate: Optional[float] = None
    min_heart_rate: Optional[float] = None
    avg_temperature: Optional[float] = None
    avg_spo2: Optional[float] = None
    readings_count: int = 0


class StatsOverviewResponse(BaseModel):
    """Response from /stats/overview endpoint."""
    heart_rate: VitalStats
    temperature: VitalStats
    spo2: VitalStats
    total_readings: int
    active_devices: int
    days_tracked: int
    daily_breakdown: List[DailyStat]
    last_updated: datetime
