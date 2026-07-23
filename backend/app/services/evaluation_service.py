"""
When a ticket is marked resolved, this engine grades the trainee's performance
by feeding the AI provider the full transcript (chat + terminal commands +
notes + resolution) against the scenario's known root cause and correct steps.
"""
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.chat import ChatMessage
from app.models.gamification import TicketEvaluation, XPLog
from app.models.terminal import TerminalCommandLog, TerminalSession
from app.models.ticket import Ticket
from app.models.user import User
from app.services.ai_provider import get_ai_provider
from app.services.hint_service import HINT_POINTS_COST

DIFFICULTY_XP_BASE = {
    "easy": 50,
    "medium": 100,
    "hard": 175,
    "expert": 275,
    "interview": 350,
}


def _gather_transcript(db: Session, ticket: Ticket) -> str:
    parts = [f"Issue description: {ticket.issue_description}", f"Resolution submitted: {ticket.resolution}"]

    if ticket.ai_employee:
        messages = (
            db.query(ChatMessage)
            .filter(ChatMessage.ai_employee_id == ticket.ai_employee.id)
            .order_by(ChatMessage.created_at.asc())
            .all()
        )
        chat_log = "\n".join(f"{m.sender.value}: {m.content}" for m in messages)
        parts.append(f"Chat transcript:\n{chat_log}")

    session = db.query(TerminalSession).filter(TerminalSession.ticket_id == ticket.id).first()
    if session:
        commands = (
            db.query(TerminalCommandLog)
            .filter(TerminalCommandLog.session_id == session.id)
            .order_by(TerminalCommandLog.executed_at.asc())
            .all()
        )
        cmd_log = "\n".join(f"$ {c.command}\n{c.output}" for c in commands)
        parts.append(f"Terminal commands run:\n{cmd_log}")

    if ticket.hints_used > 0:
        parts.append(
            f"Note: the trainee requested {ticket.hints_used} AI hint(s) during this ticket. "
            f"This is acceptable but should be reflected in a slightly lower problem_solving_score "
            f"than an identical performance reached with zero hints."
        )

    return "\n\n".join(parts)


def evaluate_ticket(db: Session, ticket: Ticket, user: User) -> TicketEvaluation:
    transcript = _gather_transcript(db, ticket)
    scenario = ticket.scenario

    system_prompt = (
        "You are an expert IT support training evaluator, grading a trainee's handling of a "
        "helpdesk ticket against the scenario's known root cause and ideal resolution steps. "
        "Be fair but rigorous. Scores are 0-100."
    )
    user_prompt = f"""
Root cause (ground truth): {scenario.root_cause}
Ideal resolution steps: {scenario.correct_resolution_steps}
Common wrong paths to watch for: {scenario.common_wrong_paths}

Trainee's full transcript:
{transcript}

Return JSON exactly like:
{{
  "problem_solving_score": number 0-100,
  "communication_score": number 0-100,
  "technical_score": number 0-100,
  "customer_satisfaction_score": number 0-100,
  "missed_steps": ["short phrases describing any ideal steps the trainee skipped"],
  "better_solutions": ["short phrases suggesting a better approach, if any"],
  "feedback_summary": "3-5 sentence constructive summary of performance"
}}
""".strip()

    provider = get_ai_provider()
    result = provider.complete_json(system_prompt, user_prompt, max_tokens=1200)

    overall = round(
        (
            result["problem_solving_score"]
            + result["communication_score"]
            + result["technical_score"]
            + result["customer_satisfaction_score"]
        )
        / 4,
        1,
    )

    time_taken = int((datetime.now(timezone.utc) - ticket.started_at).total_seconds())
    base_xp = DIFFICULTY_XP_BASE.get(ticket.difficulty.value, 100)
    xp_awarded = int(base_xp * (overall / 100))

    # Apply the hint point penalty AFTER computing the base score, so hint
    # usage always costs a fixed, predictable amount regardless of how the
    # AI evaluator scored the rest of the performance.
    hint_penalty = ticket.hints_used * HINT_POINTS_COST
    xp_awarded = max(0, xp_awarded - hint_penalty)

    coins_awarded = int(xp_awarded * 0.5)

    evaluation = TicketEvaluation(
        ticket_id=ticket.id,
        overall_score=overall,
        problem_solving_score=result["problem_solving_score"],
        communication_score=result["communication_score"],
        technical_score=result["technical_score"],
        customer_satisfaction_score=result["customer_satisfaction_score"],
        time_taken_seconds=time_taken,
        missed_steps=result.get("missed_steps", []),
        better_solutions=result.get("better_solutions", []),
        feedback_summary=result.get("feedback_summary", ""),
        xp_awarded=xp_awarded,
        coins_awarded=coins_awarded,
    )
    db.add(evaluation)

    user.xp += xp_awarded
    user.coins += coins_awarded
    user.level = 1 + user.xp // 500
    reason = f"Resolved ticket {ticket.ticket_number}"
    if hint_penalty:
        reason += f" (-{hint_penalty} XP for {ticket.hints_used} hint(s) used)"
    db.add(XPLog(user_id=user.id, amount=xp_awarded, reason=reason))

    db.commit()
    db.refresh(evaluation)
    return evaluation