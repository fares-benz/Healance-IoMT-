"""
─── AI Insights Router ─────────────────────────────────────────────────────────
Endpoints: GET /ai/insights
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas.ai_stats import AIInsightsResponse
from app.services.auth_service import get_current_user
from app.services.ai_service import get_ai_insights

router = APIRouter()


@router.get(
    "/insights",
    response_model=AIInsightsResponse,
    summary="Get AI health insights",
    description=(
        "Analyze the user's recent sensor data and return AI-powered health insights. "
        "Includes overall health status, personalized recommendations, and anomaly detection."
    ),
)
def insights(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get AI-powered health insights based on recent sensor data."""
    return get_ai_insights(db, current_user.id)