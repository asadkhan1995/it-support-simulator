import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class TicketPriority(str, enum.Enum):
    P1_CRITICAL = "P1_critical"
    P2_HIGH = "P2_high"
    P3_MEDIUM = "P3_medium"
    P4_LOW = "P4_low"


class TicketStatus(str, enum.Enum):
    NEW = "new"
    IN_PROGRESS = "in_progress"
    WAITING_ON_USER = "waiting_on_user"
    ESCALATED = "escalated"
    RESOLVED = "resolved"
    CLOSED = "closed"


class TicketDifficulty(str, enum.Enum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"
    EXPERT = "expert"
    INTERVIEW = "interview"


class GameMode(str, enum.Enum):
    CAREER = "career"
    SANDBOX = "sandbox"
    INTERVIEW = "interview"
    COMPANY = "company"
    DAILY_CHALLENGE = "daily_challenge"
    WEEKLY_CHALLENGE = "weekly_challenge"
    MONTHLY_CHALLENGE = "monthly_challenge"


class Ticket(Base):
    __tablename__ = "tickets"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ticket_number: Mapped[str] = mapped_column(String(20), unique=True, index=True, nullable=False)

    assigned_user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    scenario_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("scenarios.id"), nullable=False)

    priority: Mapped[TicketPriority] = mapped_column(
        Enum(TicketPriority, name="ticket_priority", values_callable=lambda x: [e.value for e in x])
    )
    status: Mapped[TicketStatus] = mapped_column(
        Enum(TicketStatus, name="ticket_status", values_callable=lambda x: [e.value for e in x]),
        default=TicketStatus.NEW,
    )
    difficulty: Mapped[TicketDifficulty] = mapped_column(
        Enum(TicketDifficulty, name="ticket_difficulty", values_callable=lambda x: [e.value for e in x])
    )
    game_mode: Mapped[GameMode] = mapped_column(
        Enum(GameMode, name="game_mode", values_callable=lambda x: [e.value for e in x]),
        default=GameMode.CAREER,
    )

    company_name: Mapped[str] = mapped_column(String(150), nullable=False)
    department: Mapped[str] = mapped_column(String(100), nullable=False)
    requester_name: Mapped[str] = mapped_column(String(100), nullable=False)
    asset_tag: Mapped[str] = mapped_column(String(50), nullable=False)
    operating_system: Mapped[str] = mapped_column(String(50), nullable=False)

    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    issue_description: Mapped[str] = mapped_column(Text, nullable=False)
    root_cause: Mapped[str] = mapped_column(Text, nullable=False)  # hidden from user, used for AI grading

    resolution: Mapped[str | None] = mapped_column(Text, nullable=True)

    hints_used: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    assigned_user = relationship("User", back_populates="tickets")
    scenario = relationship("Scenario", back_populates="tickets")
    ai_employee = relationship("AIEmployee", back_populates="ticket", uselist=False, cascade="all, delete-orphan")
    notes = relationship("TicketNote", back_populates="ticket", cascade="all, delete-orphan")
    attachments = relationship("TicketAttachment", back_populates="ticket", cascade="all, delete-orphan")
    terminal_sessions = relationship("TerminalSession", back_populates="ticket", cascade="all, delete-orphan")
    evaluation = relationship("TicketEvaluation", back_populates="ticket", uselist=False, cascade="all, delete-orphan")
    hints = relationship(
        "TicketHint", back_populates="ticket", cascade="all, delete-orphan", order_by="TicketHint.created_at"
    )


class TicketNote(Base):
    __tablename__ = "ticket_notes"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ticket_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tickets.id"), nullable=False)
    author: Mapped[str] = mapped_column(String(100), nullable=False)  # "engineer" | "system" | ai employee name
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    ticket = relationship("Ticket", back_populates="notes")


class TicketAttachment(Base):
    __tablename__ = "ticket_attachments"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ticket_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tickets.id"), nullable=False)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    file_url: Mapped[str] = mapped_column(String(500), nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    ticket = relationship("Ticket", back_populates="attachments")


class TicketHint(Base):
    """A single AI-generated hint requested by the trainee during an active ticket."""

    __tablename__ = "ticket_hints"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ticket_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tickets.id"), nullable=False)
    hint_number: Mapped[int] = mapped_column(Integer, nullable=False)  # 1st, 2nd, 3rd hint for this ticket
    hint_text: Mapped[str] = mapped_column(Text, nullable=False)
    points_cost: Mapped[int] = mapped_column(Integer, default=5, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    ticket = relationship("Ticket", back_populates="hints")