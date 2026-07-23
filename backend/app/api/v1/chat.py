import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.chat import ChatMessage
from app.models.ticket import Ticket
from app.models.user import User
from app.schemas.ticket import ChatMessageCreate, ChatMessageOut
from app.services.chat_service import generate_employee_reply

router = APIRouter(prefix="/tickets/{ticket_id}/chat", tags=["chat"])


def _get_ticket_with_employee(db: Session, ticket_id: uuid.UUID, user: User) -> Ticket:
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    if ticket.assigned_user_id != user.id and user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Not your ticket")
    if not ticket.ai_employee:
        raise HTTPException(status_code=400, detail="This ticket has no AI employee to chat with")
    return ticket


@router.get("/", response_model=list[ChatMessageOut])
def get_chat_history(
    ticket_id: uuid.UUID, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
):
    ticket = _get_ticket_with_employee(db, ticket_id, current_user)
    return (
        db.query(ChatMessage)
        .filter(ChatMessage.ai_employee_id == ticket.ai_employee.id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )


@router.post("/", response_model=ChatMessageOut)
def send_chat_message(
    ticket_id: uuid.UUID,
    payload: ChatMessageCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ticket = _get_ticket_with_employee(db, ticket_id, current_user)
    return generate_employee_reply(db, ticket, ticket.ai_employee, payload.content)
