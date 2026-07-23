"""
Hint generation service.

Fixes the original version's core bug: it generated hints from the scenario's
root cause alone, with no visibility into what the trainee had already tried
in chat or the terminal -- so hints frequently repeated ground already covered
by the AI employee's own responses.

This version feeds the full chat transcript, terminal command log, and the
text of any previously-given hints into the prompt, and explicitly instructs
the model not to repeat any of it. Hints also escalate in specificity by
hint number (1 = general direction, 2 = narrower category of action,
3 = quite specific about *where* to look, while still requiring the trainee
to run the diagnostic and interpret it themselves).

NOTE: This assumes your Ticket model has an `ai_employee` relationship and a
`hints_used` integer column, and that a `TicketHint` model exists with fields
(ticket_id, hint_number, hint_text, points_cost, created_at) -- matching what
was set up in your migration. If your actual model/field names differ, adjust
the imports and attribute names below accordingly.
"""
from sqlalchemy.orm import Session

from app.models.chat import ChatMessage
from app.models.terminal import TerminalCommandLog, TerminalSession
from app.models.ticket import Ticket
from app.services.ai_provider import get_ai_provider

MAX_HINTS = 3
HINT_POINTS_COST = 5

# Import TicketHint from wherever it actually lives in your project.
# It was added alongside the `hints_used` column on Ticket -- most likely in
# app/models/ticket.py itself, or a new app/models/hint.py.
from app.models.ticket import TicketHint  # noqa: E402  -- adjust path if needed


class HintLimitReachedError(Exception):
    pass


def _gather_context(db: Session, ticket: Ticket) -> str:
    """Same pattern as evaluation_service._gather_transcript: pull everything
    that's happened on this ticket so far, so the hint can be aware of it."""
    parts = [f"Issue description (what the trainee sees): {ticket.issue_description}"]

    if ticket.ai_employee:
        messages = (
            db.query(ChatMessage)
            .filter(ChatMessage.ai_employee_id == ticket.ai_employee.id)
            .order_by(ChatMessage.created_at.asc())
            .all()
        )
        if messages:
            chat_log = "\n".join(f"{m.sender.value}: {m.content}" for m in messages)
            parts.append(f"Chat transcript so far:\n{chat_log}")
        else:
            parts.append("Chat transcript so far: (nothing sent yet)")

    session = db.query(TerminalSession).filter(TerminalSession.ticket_id == ticket.id).first()
    if session:
        commands = (
            db.query(TerminalCommandLog)
            .filter(TerminalCommandLog.session_id == session.id)
            .order_by(TerminalCommandLog.executed_at.asc())
            .all()
        )
        if commands:
            cmd_log = "\n".join(f"$ {c.command}\n{c.output}" for c in commands)
            parts.append(f"Terminal commands run so far:\n{cmd_log}")
        else:
            parts.append("Terminal commands run so far: (none yet)")
    else:
        parts.append("Terminal commands run so far: (none yet)")

    previous_hints = (
        db.query(TicketHint)
        .filter(TicketHint.ticket_id == ticket.id)
        .order_by(TicketHint.hint_number.asc())
        .all()
    )
    if previous_hints:
        hints_text = "\n".join(f"Hint {h.hint_number}: {h.hint_text}" for h in previous_hints)
        parts.append(f"Hints already given (do NOT repeat these):\n{hints_text}")

    return "\n\n".join(parts)


def request_hint(db: Session, ticket: Ticket) -> TicketHint:
    if ticket.hints_used >= MAX_HINTS:
        raise HintLimitReachedError(f"Maximum of {MAX_HINTS} hints already used on this ticket.")

    next_hint_number = ticket.hints_used + 1
    scenario = ticket.scenario
    context = _gather_context(db, ticket)

    specificity_guidance = {
        1: "Give a general direction for what category of thing to investigate next. Do not name a specific command or tool yet.",
        2: "Be more specific: name the general type of diagnostic to run (e.g. 'check the user's group membership' or 'check applied policies'), but do not give the exact command.",
        3: "Be quite specific about where to look or what to check, including naming a likely tool or command category -- but still require the trainee to run it and interpret the result themselves. Do not state the root cause or the fix outright.",
    }[next_hint_number]

    system_prompt = (
        "You are an IT training assistant giving a single hint to a trainee working an IT "
        "support ticket. You know the real root cause and ideal resolution steps, but the "
        "trainee must discover them through their own investigation -- your job is only to "
        "nudge them toward the next thing they haven't tried yet.\n\n"
        "CRITICAL RULES:\n"
        "- Read the chat transcript, terminal history, and any previous hints below carefully. "
        "Never repeat information, suggestions, or questions that already appear there -- if the "
        "AI employee already told the trainee to check Event Viewer, do not suggest that again; "
        "point to something genuinely not yet covered.\n"
        "- Never state the root cause or the exact fix.\n"
        f"- {specificity_guidance}\n"
        "- One or two sentences only."
    )

    user_prompt = f"""
Root cause (ground truth, do not reveal): {scenario.root_cause}
Ideal resolution steps (do not reveal as a list): {scenario.correct_resolution_steps}

Ticket history so far:
{context}

This is hint number {next_hint_number} of {MAX_HINTS}. Give ONLY the hint text, nothing else.
""".strip()

    provider = get_ai_provider()
    hint_text = provider.complete_text(system_prompt, user_prompt, max_tokens=150).strip()

    hint = TicketHint(
        ticket_id=ticket.id,
        hint_number=next_hint_number,
        hint_text=hint_text,
        points_cost=HINT_POINTS_COST,
    )
    db.add(hint)
    ticket.hints_used = next_hint_number
    db.commit()
    db.refresh(hint)
    return hint