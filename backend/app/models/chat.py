import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class SenderType(str, enum.Enum):
    ENGINEER = "engineer"
    AI_EMPLOYEE = "ai_employee"
    SYSTEM = "system"


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ai_employee_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("ai_employees.id"), nullable=False)
    sender: Mapped[SenderType] = mapped_column(
        Enum(SenderType, name="sender_type", values_callable=lambda x: [e.value for e in x])
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    ai_employee = relationship("AIEmployee", back_populates="messages")