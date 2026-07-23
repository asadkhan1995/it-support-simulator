import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.ticket import Ticket, TicketNote, TicketStatus
from app.models.user import User
from app.schemas.ticket import (
    TicketEvaluationOut,
    TicketHintOut,
    TicketNoteCreate,
    TicketNoteOut,
    TicketOut,
    TicketResolveRequest,
)
from app.services.evaluation_service import evaluate_ticket
from app.services.hint_service import HintLimitReachedError, request_hint
router = APIRouter(prefix="/tickets", tags=["tickets"])


def _get_owned_ticket(db: Session, ticket_id: uuid.UUID, user: User) -> Ticket:
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    if ticket.assigned_user_id != user.id and user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Not your ticket")
    return ticket


@router.get("/", response_model=list[TicketOut])
def list_my_tickets(
    status_filter: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Ticket).filter(Ticket.assigned_user_id == current_user.id)
    if status_filter:
        query = query.filter(Ticket.status == TicketStatus(status_filter))
    return query.order_by(Ticket.started_at.desc()).all()


@router.get("/{ticket_id}", response_model=TicketOut)
def get_ticket(ticket_id: uuid.UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return _get_owned_ticket(db, ticket_id, current_user)


@router.post("/{ticket_id}/notes", response_model=TicketNoteOut)
def add_note(
    ticket_id: uuid.UUID,
    payload: TicketNoteCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ticket = _get_owned_ticket(db, ticket_id, current_user)
    if ticket.status == TicketStatus.NEW:
        ticket.status = TicketStatus.IN_PROGRESS
    note = TicketNote(ticket_id=ticket.id, author=current_user.username, content=payload.content)
    db.add(note)
    db.commit()
    db.refresh(note)
    return note


@router.get("/{ticket_id}/notes", response_model=list[TicketNoteOut])
def list_notes(ticket_id: uuid.UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    ticket = _get_owned_ticket(db, ticket_id, current_user)
    return (
        db.query(TicketNote)
        .filter(TicketNote.ticket_id == ticket.id)
        .order_by(TicketNote.created_at.asc())
        .all()
    )


@router.get("/{ticket_id}/hints", response_model=list[TicketHintOut])
def list_hints(ticket_id: uuid.UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Returns hints already requested for this ticket (so the panel can
    restore state on page refresh instead of losing them)."""
    ticket = _get_owned_ticket(db, ticket_id, current_user)
    return ticket.hints


@router.post("/{ticket_id}/hint", response_model=TicketHintOut)
def get_hint(ticket_id: uuid.UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    ticket = _get_owned_ticket(db, ticket_id, current_user)
    if ticket.status in (TicketStatus.RESOLVED, TicketStatus.CLOSED):
        raise HTTPException(status_code=400, detail="Ticket already resolved, hints are no longer available")
    try:
        return request_hint(db, ticket)
    except HintLimitReachedError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/{ticket_id}/resolve", response_model=TicketEvaluationOut)
def resolve_ticket(
    ticket_id: uuid.UUID,
    payload: TicketResolveRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ticket = _get_owned_ticket(db, ticket_id, current_user)
    if ticket.status in (TicketStatus.RESOLVED, TicketStatus.CLOSED):
        raise HTTPException(status_code=400, detail="Ticket already resolved")

    ticket.resolution = payload.resolution
    ticket.status = TicketStatus.RESOLVED
    ticket.resolved_at = datetime.utcnow()
    db.commit()
    db.refresh(ticket)

    evaluation = evaluate_ticket(db, ticket, current_user)
    return evaluation