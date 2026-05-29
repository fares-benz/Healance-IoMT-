"""
─── Stats Router ───────────────────────────────────────────────────────────────
Endpoints: GET /stats/overview
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.schemas.ai_stats import StatsOverviewResponse
from app.services.auth_service import get_current_user
from app.services.stats_service import get_stats_overview

router = APIRouter()


@router.get(
    "/overview",
    response_model=StatsOverviewResponse,
    summary="Get dashboard statistics",
    description=(
        "Returns aggregated statistics for the user's dashboard including "
        "vital sign summaries, trends, device info, and daily breakdowns."
    ),
)
def overview(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get aggregated dashboard statistics."""
    return get_stats_overview(db, current_user.id)