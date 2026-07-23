from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin
from app.db.session import get_db
from app.models.ticket import Ticket, TicketStatus
from app.models.user import User
from app.schemas.user import UserOut

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/users", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db), _admin: User = Depends(get_current_admin)):
    return db.query(User).order_by(User.created_at.desc()).all()


@router.post("/users/{user_id}/deactivate")
def deactivate_user(user_id: str, db: Session = Depends(get_db), _admin: User = Depends(get_current_admin)):
    user = db.query(User).filter(User.id == user_id).first()
    if user:
        user.is_active = False
        db.commit()
    return {"ok": True}


@router.get("/analytics/overview")
def analytics_overview(db: Session = Depends(get_db), _admin: User = Depends(get_current_admin)):
    total_users = db.query(func.count(User.id)).scalar()
    total_tickets = db.query(func.count(Ticket.id)).scalar()
    resolved_tickets = db.query(func.count(Ticket.id)).filter(Ticket.status == TicketStatus.RESOLVED).scalar()
    avg_xp = db.query(func.avg(User.xp)).scalar() or 0

    tickets_by_difficulty = dict(
        db.query(Ticket.difficulty, func.count(Ticket.id)).group_by(Ticket.difficulty).all()
    )

    return {
        "total_users": total_users,
        "total_tickets": total_tickets,
        "resolved_tickets": resolved_tickets,
        "resolution_rate": round((resolved_tickets / total_tickets) * 100, 1) if total_tickets else 0,
        "average_xp_per_user": round(float(avg_xp), 1),
        "tickets_by_difficulty": {str(k): v for k, v in tickets_by_difficulty.items()},
    }
