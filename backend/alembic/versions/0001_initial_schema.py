"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-07-08

"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS \"uuid-ossp\"")

    auth_provider = postgresql.ENUM("local", "google", "github", name="auth_provider", create_type=False)
    user_role = postgresql.ENUM("student", "admin", name="user_role", create_type=False)
    ticket_priority = postgresql.ENUM("P1_critical", "P2_high", "P3_medium", "P4_low", name="ticket_priority", create_type=False)
    ticket_status = postgresql.ENUM(
        "new", "in_progress", "waiting_on_user", "escalated", "resolved", "closed", name="ticket_status", create_type=False
    )
    ticket_difficulty = postgresql.ENUM("easy", "medium", "hard", "expert", "interview", name="ticket_difficulty", create_type=False)
    game_mode = postgresql.ENUM(
        "career", "sandbox", "interview", "company", "daily_challenge", "weekly_challenge", "monthly_challenge",
        name="game_mode", create_type=False
    )
    sender_type = postgresql.ENUM("engineer", "ai_employee", "system", name="sender_type", create_type=False)

    bind = op.get_bind()
    for enum in (auth_provider, user_role, ticket_priority, ticket_status, ticket_difficulty, game_mode, sender_type):
        enum.create(bind, checkfirst=True)

    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("email", sa.String(255), unique=True, nullable=False),
        sa.Column("username", sa.String(50), unique=True, nullable=False),
        sa.Column("hashed_password", sa.String(255), nullable=True),
        sa.Column("auth_provider", auth_provider, nullable=False, server_default="local"),
        sa.Column("role", user_role, nullable=False, server_default="student"),
        sa.Column("avatar_url", sa.String(500), nullable=True),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("is_verified", sa.Boolean, nullable=False, server_default=sa.false()),
        sa.Column("xp", sa.Integer, nullable=False, server_default="0"),
        sa.Column("coins", sa.Integer, nullable=False, server_default="0"),
        sa.Column("level", sa.Integer, nullable=False, server_default="1"),
        sa.Column("current_streak", sa.Integer, nullable=False, server_default="0"),
        sa.Column("longest_streak", sa.Integer, nullable=False, server_default="0"),
        sa.Column("last_login_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "scenarios",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("topic", sa.String(100), nullable=False),
        sa.Column("operating_system", sa.String(50), nullable=False),
        sa.Column("difficulty", sa.String(20), nullable=False),
        sa.Column("environment", sa.String(50), nullable=False, server_default="corporate"),
        sa.Column("root_cause", sa.Text, nullable=False),
        sa.Column("correct_resolution_steps", postgresql.JSONB, nullable=False, server_default="[]"),
        sa.Column("common_wrong_paths", postgresql.JSONB, nullable=False, server_default="[]"),
        sa.Column("random_events", postgresql.JSONB, nullable=False, server_default="[]"),
        sa.Column("tags", postgresql.ARRAY(sa.String), nullable=False, server_default="{}"),
        sa.Column("is_ai_generated", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("generation_seed", postgresql.JSONB, nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "tickets",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("ticket_number", sa.String(20), unique=True, nullable=False),
        sa.Column("assigned_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("scenario_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("scenarios.id"), nullable=False),
        sa.Column("priority", ticket_priority, nullable=False),
        sa.Column("status", ticket_status, nullable=False, server_default="new"),
        sa.Column("difficulty", ticket_difficulty, nullable=False),
        sa.Column("game_mode", game_mode, nullable=False, server_default="career"),
        sa.Column("company_name", sa.String(150), nullable=False),
        sa.Column("department", sa.String(100), nullable=False),
        sa.Column("requester_name", sa.String(100), nullable=False),
        sa.Column("asset_tag", sa.String(50), nullable=False),
        sa.Column("operating_system", sa.String(50), nullable=False),
        sa.Column("subject", sa.String(255), nullable=False),
        sa.Column("issue_description", sa.Text, nullable=False),
        sa.Column("root_cause", sa.Text, nullable=False),
        sa.Column("resolution", sa.Text, nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
    )

    op.create_table(
        "ai_employees",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("ticket_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("tickets.id"), nullable=False, unique=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("age", sa.Integer, nullable=False),
        sa.Column("department", sa.String(100), nullable=False),
        sa.Column("job_title", sa.String(100), nullable=False),
        sa.Column("personality", sa.String(50), nullable=False),
        sa.Column("mood", sa.String(50), nullable=False),
        sa.Column("technical_skill", sa.Integer, nullable=False, server_default="1"),
        sa.Column("patience_level", sa.Integer, nullable=False, server_default="5"),
        sa.Column("typing_speed", sa.Integer, nullable=False, server_default="5"),
        sa.Column("knowledge_level", sa.Integer, nullable=False, server_default="3"),
        sa.Column("frustration_level", sa.Integer, nullable=False, server_default="1"),
        sa.Column("avatar_seed", sa.String(100), nullable=False, server_default="default"),
    )

    op.create_table(
        "chat_messages",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("ai_employee_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("ai_employees.id"), nullable=False),
        sa.Column("sender", sender_type, nullable=False),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "ticket_notes",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("ticket_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("tickets.id"), nullable=False),
        sa.Column("author", sa.String(100), nullable=False),
        sa.Column("content", sa.Text, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "ticket_attachments",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("ticket_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("tickets.id"), nullable=False),
        sa.Column("file_name", sa.String(255), nullable=False),
        sa.Column("file_url", sa.String(500), nullable=False),
        sa.Column("content_type", sa.String(100), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "terminal_sessions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("ticket_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("tickets.id"), nullable=False),
        sa.Column("machine_state", postgresql.JSONB, nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "terminal_command_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("session_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("terminal_sessions.id"), nullable=False),
        sa.Column("command", sa.Text, nullable=False),
        sa.Column("output", sa.Text, nullable=False),
        sa.Column("executed_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "achievements",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("code", sa.String(50), unique=True, nullable=False),
        sa.Column("name", sa.String(150), nullable=False),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("icon", sa.String(50), nullable=False, server_default="trophy"),
        sa.Column("xp_reward", sa.Integer, nullable=False, server_default="0"),
        sa.Column("coin_reward", sa.Integer, nullable=False, server_default="0"),
    )

    op.create_table(
        "user_achievements",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("achievement_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("achievements.id"), nullable=False),
        sa.Column("earned_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "xp_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("amount", sa.Integer, nullable=False),
        sa.Column("reason", sa.String(255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "ticket_evaluations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("ticket_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("tickets.id"), nullable=False, unique=True),
        sa.Column("overall_score", sa.Float, nullable=False),
        sa.Column("problem_solving_score", sa.Float, nullable=False),
        sa.Column("communication_score", sa.Float, nullable=False),
        sa.Column("technical_score", sa.Float, nullable=False),
        sa.Column("customer_satisfaction_score", sa.Float, nullable=False),
        sa.Column("time_taken_seconds", sa.Integer, nullable=False),
        sa.Column("missed_steps", postgresql.JSONB, nullable=False, server_default="[]"),
        sa.Column("better_solutions", postgresql.JSONB, nullable=False, server_default="[]"),
        sa.Column("feedback_summary", sa.Text, nullable=False),
        sa.Column("xp_awarded", sa.Integer, nullable=False, server_default="0"),
        sa.Column("coins_awarded", sa.Integer, nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("ticket_evaluations")
    op.drop_table("xp_logs")
    op.drop_table("user_achievements")
    op.drop_table("achievements")
    op.drop_table("terminal_command_logs")
    op.drop_table("terminal_sessions")
    op.drop_table("ticket_attachments")
    op.drop_table("ticket_notes")
    op.drop_table("chat_messages")
    op.drop_table("ai_employees")
    op.drop_table("tickets")
    op.drop_table("scenarios")
    op.drop_table("users")

    for enum_name in (
        "sender_type", "game_mode", "ticket_difficulty", "ticket_status", "ticket_priority", "user_role", "auth_provider",
    ):
        op.execute(f"DROP TYPE IF EXISTS {enum_name}")
