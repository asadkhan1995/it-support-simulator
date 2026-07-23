
from datetime import datetime
import uuid

from pydantic import BaseModel, Field


class ScenarioGenerateRequest(BaseModel):
    topic: str | None = None  # if None, AI picks randomly from supported topics
    operating_system: str | None = None
    difficulty: str = Field(default="medium")  # easy | medium | hard | expert | interview
    game_mode: str = Field(default="career")
    ai_provider: str | None = None  # overrides default provider for this generation


class AIEmployeeOut(BaseModel):
    id: uuid.UUID
    name: str
    age: int
    department: str
    job_title: str
    personality: str
    mood: str
    technical_skill: int
    patience_level: int
    typing_speed: int
    knowledge_level: int
    frustration_level: int
    avatar_seed: str

    class Config:
        from_attributes = True


class TicketOut(BaseModel):
    id: uuid.UUID
    ticket_number: str
    priority: str
    status: str
    difficulty: str
    game_mode: str
    company_name: str
    department: str
    requester_name: str
    asset_tag: str
    operating_system: str
    subject: str
    issue_description: str
    resolution: str | None
    started_at: datetime
    resolved_at: datetime | None
    hints_used: int = 0
    ai_employee: AIEmployeeOut | None = None

    class Config:
        from_attributes = True


class TicketNoteCreate(BaseModel):
    content: str = Field(min_length=1, max_length=5000)


class TicketNoteOut(BaseModel):
    id: uuid.UUID
    author: str
    content: str
    created_at: datetime

    class Config:
        from_attributes = True


class TicketResolveRequest(BaseModel):
    resolution: str = Field(min_length=10, max_length=5000)


class ChatMessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=3000)


class ChatMessageOut(BaseModel):
    id: uuid.UUID
    sender: str
    content: str
    created_at: datetime

    class Config:
        from_attributes = True


class TerminalCommandRequest(BaseModel):
    command: str = Field(min_length=1, max_length=1000)


class TerminalCommandOut(BaseModel):
    command: str
    output: str
    executed_at: datetime


class TicketEvaluationOut(BaseModel):
    overall_score: float
    problem_solving_score: float
    communication_score: float
    technical_score: float
    customer_satisfaction_score: float
    time_taken_seconds: int
    missed_steps: list[str]
    better_solutions: list[str]
    feedback_summary: str
    xp_awarded: int
    coins_awarded: int

    class Config:
        from_attributes = True


class TicketHintOut(BaseModel):
    id: uuid.UUID
    hint_number: int
    hint_text: str
    points_cost: int
    created_at: datetime

    class Config:
        from_attributes = True