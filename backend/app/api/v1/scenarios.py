from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.ticket import ScenarioGenerateRequest, TicketOut
from app.services.scenario_generator import SUPPORTED_TOPICS, generate_scenario_and_ticket

router = APIRouter(prefix="/scenarios", tags=["scenarios"])


@router.get("/topics")
def list_topics():
    return {"topics": SUPPORTED_TOPICS}


@router.post("/generate", response_model=TicketOut)
def generate_scenario(
    payload: ScenarioGenerateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ticket = generate_scenario_and_ticket(
        db=db,
        user_id=current_user.id,
        topic=payload.topic,
        operating_system=payload.operating_system,
        difficulty=payload.difficulty,
        game_mode=payload.game_mode,
        ai_provider_name=payload.ai_provider,
    )
    return ticket
