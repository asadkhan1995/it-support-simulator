import uuid

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class AIEmployee(Base):
    """A simulated end-user/employee attached to a ticket, with an AI-driven personality."""

    __tablename__ = "ai_employees"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ticket_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("tickets.id"), nullable=False, unique=True)

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    age: Mapped[int] = mapped_column(Integer, nullable=False)
    department: Mapped[str] = mapped_column(String(100), nullable=False)
    job_title: Mapped[str] = mapped_column(String(100), nullable=False)

    personality: Mapped[str] = mapped_column(String(255), nullable=False)  # e.g. "impatient", "friendly", "anxious"
    mood: Mapped[str] = mapped_column(String(255), nullable=False)  # current emotional state, can shift during chat
    technical_skill: Mapped[int] = mapped_column(Integer, default=1)  # 1-10
    patience_level: Mapped[int] = mapped_column(Integer, default=5)  # 1-10
    typing_speed: Mapped[int] = mapped_column(Integer, default=5)  # 1-10, affects simulated delay
    knowledge_level: Mapped[int] = mapped_column(Integer, default=3)  # 1-10
    frustration_level: Mapped[int] = mapped_column(Integer, default=1)  # 1-10, rises with poor service

    avatar_seed: Mapped[str] = mapped_column(String(100), default="default")

    ticket = relationship("Ticket", back_populates="ai_employee")
    messages = relationship("ChatMessage", back_populates="ai_employee", cascade="all, delete-orphan")