"""
Drives the AI employee's replies inside a ticket's chat thread. The employee's
personality/mood/skill attributes are woven into the system prompt so replies
feel consistent with who they are, and frustration can escalate if the trainee
handles things poorly.
"""
from sqlalchemy.orm import Session

from app.models.ai_employee import AIEmployee
from app.models.chat import ChatMessage, SenderType
from app.models.ticket import Ticket
from app.services.ai_provider import get_ai_provider


def _system_prompt_for_employee(employee: AIEmployee, ticket: Ticket) -> str:
    return f"""
You are role-playing as {employee.name}, a {employee.age}-year-old {employee.job_title} in the
{employee.department} department at {ticket.company_name}. You are chatting with an IT support
engineer about this problem: "{ticket.issue_description}"

Your personality is {employee.personality}. Your current mood is {employee.mood}.
Your technical skill is {employee.technical_skill}/10 (low = you don't understand jargon, describe
things in plain terms and may misreport details; high = you're technically literate).
Your patience level is {employee.patience_level}/10.
Your frustration level is {employee.frustration_level}/10 (rises if the engineer is slow, rude, or
asks you to repeat yourself; falls if they're clear, empathetic, and making progress).

Rules:
- Stay fully in character. Never reveal the ticket's real root cause or act like you know the fix.
- Respond like a real chat message: short, natural, occasionally typos if frustration is high.
- If asked to run a command or check something, respond as a non-expert would (describe what you see
  in plain language) unless your technical_skill is high.
- Do not break the fourth wall or mention that you are an AI.
""".strip()


def generate_employee_reply(db: Session, ticket: Ticket, employee: AIEmployee, engineer_message: str) -> ChatMessage:
    # Persist the engineer's message first
    engineer_msg = ChatMessage(ai_employee_id=employee.id, sender=SenderType.ENGINEER, content=engineer_message)
    db.add(engineer_msg)
    db.flush()

    history = (
        db.query(ChatMessage)
        .filter(ChatMessage.ai_employee_id == employee.id)
        .order_by(ChatMessage.created_at.asc())
        .all()
    )

    conversation_transcript = "\n".join(
        f"{'Engineer' if m.sender == SenderType.ENGINEER else employee.name}: {m.content}" for m in history
    )

    provider = get_ai_provider()
    system_prompt = _system_prompt_for_employee(employee, ticket)
    reply_text = provider.complete_text(
        system_prompt,
        f"Conversation so far:\n{conversation_transcript}\n\nRespond with your next chat message only.",
        max_tokens=300,
    )

    ai_msg = ChatMessage(ai_employee_id=employee.id, sender=SenderType.AI_EMPLOYEE, content=reply_text.strip())
    db.add(ai_msg)
    db.commit()
    db.refresh(ai_msg)
    return ai_msg
