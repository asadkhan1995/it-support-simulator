import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.ticket import Ticket
from app.models.user import User
from app.schemas.ticket import TerminalCommandOut, TerminalCommandRequest
from app.services.terminal_simulator import execute_command

router = APIRouter(prefix="/tickets/{ticket_id}/terminal", tags=["terminal"])


@router.post("/execute", response_model=TerminalCommandOut)
def run_command(
    ticket_id: uuid.UUID,
    payload: TerminalCommandRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    if ticket.assigned_user_id != current_user.id and current_user.role.value != "admin":
        raise HTTPException(status_code=403, detail="Not your ticket")

    log = execute_command(db, ticket, payload.command)
    return log
