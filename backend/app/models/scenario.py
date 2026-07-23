import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String, Text
from sqlalchemy.dialects.postgresql import ARRAY, JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class Scenario(Base):
    """A generated (or template) scenario blueprint that tickets are instantiated from."""

    __tablename__ = "scenarios"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    topic: Mapped[str] = mapped_column(String(100), nullable=False)  # e.g. "Active Directory", "Networking"
    operating_system: Mapped[str] = mapped_column(String(50), nullable=False)
    difficulty: Mapped[str] = mapped_column(String(20), nullable=False)
    environment: Mapped[str] = mapped_column(String(50), default="corporate")

    root_cause: Mapped[str] = mapped_column(Text, nullable=False)
    correct_resolution_steps: Mapped[list] = mapped_column(JSONB, default=list)
    common_wrong_paths: Mapped[list] = mapped_column(JSONB, default=list)
    random_events: Mapped[list] = mapped_column(JSONB, default=list)

    tags: Mapped[list] = mapped_column(ARRAY(String), default=list)
    is_ai_generated: Mapped[bool] = mapped_column(Boolean, default=True)
    generation_seed: Mapped[dict] = mapped_column(JSONB, default=dict)  # inputs used to generate this scenario

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    tickets = relationship("Ticket", back_populates="scenario")
