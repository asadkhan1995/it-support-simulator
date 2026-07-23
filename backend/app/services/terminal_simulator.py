"""
Realistic terminal simulator. Deterministic commands (ipconfig, whoami, hostname,
etc.) are resolved from the ticket's machine_state JSON so behavior is consistent
across calls. Commands whose realistic output depends on the specific scenario's
root cause are delegated to the AI provider, seeded with the scenario's root cause
and machine state so the output is consistent with the underlying "bug".
"""
import random
import uuid
from datetime import datetime

from sqlalchemy.orm import Session

from app.models.terminal import TerminalCommandLog, TerminalSession
from app.models.ticket import Ticket
from app.services.ai_provider import get_ai_provider

DETERMINISTIC_COMMANDS = {
    "hostname",
    "whoami",
    "ipconfig",
    "ipconfig /all",
}


def default_machine_state(ticket: Ticket) -> dict:
    # Generate the subnet's first three octets ONCE, then derive both the
    # client IP and the gateway from the SAME subnet. Previously these were
    # randomized independently, which meant the "default gateway" almost
    # never actually belonged to the client's own subnet -- producing a
    # fake, misleading "broken network" symptom on every single ticket,
    # regardless of the scenario's real root cause.
    subnet_prefix = f"10.{random.randint(0, 254)}.{random.randint(0, 254)}"
    return {
        "hostname": f"{ticket.department[:3].upper()}-{ticket.asset_tag}",
        "username": ticket.requester_name.lower().replace(" ", "."),
        "ip_address": f"{subnet_prefix}.{random.randint(2, 254)}",
        "subnet_mask": "255.255.255.0",
        "default_gateway": f"{subnet_prefix}.1",
        "dns_servers": ["10.0.0.10", "10.0.0.11"],
        "os": ticket.operating_system,
        "domain": "corp.local",
    }


def get_or_create_session(db: Session, ticket: Ticket) -> TerminalSession:
    session = db.query(TerminalSession).filter(TerminalSession.ticket_id == ticket.id).first()
    if session:
        return session
    session = TerminalSession(ticket_id=ticket.id, machine_state=default_machine_state(ticket))
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def _deterministic_output(command: str, state: dict) -> str | None:
    cmd = command.strip().lower()
    if cmd == "hostname":
        return state["hostname"]
    if cmd == "whoami":
        return f"{state['domain']}\\{state['username']}"
    if cmd in ("ipconfig", "ipconfig /all"):
        base = (
            f"Windows IP Configuration\n\n"
            f"Ethernet adapter Ethernet0:\n\n"
            f"   Connection-specific DNS Suffix  . : {state['domain']}\n"
            f"   IPv4 Address. . . . . . . . . . . : {state['ip_address']}\n"
            f"   Subnet Mask . . . . . . . . . . . : {state['subnet_mask']}\n"
            f"   Default Gateway . . . . . . . . . : {state['default_gateway']}\n"
        )
        if cmd == "ipconfig /all":
            base += (
                f"   DNS Servers . . . . . . . . . . . : {', '.join(state['dns_servers'])}\n"
                f"   Host Name . . . . . . . . . . . . : {state['hostname']}\n"
            )
        return base
    return None


def execute_command(db: Session, ticket: Ticket, command: str) -> TerminalCommandLog:
    session = get_or_create_session(db, ticket)
    state = session.machine_state

    output = _deterministic_output(command, state)

    if output is None:
        # Delegate to AI for scenario-consistent realistic output
        provider = get_ai_provider()
        system_prompt = (
            "You are simulating a Windows/Linux terminal for an IT support training scenario. "
            "Given the machine state and the ticket's real root cause, output EXACTLY what running "
            "the given command would realistically show. "
            "CRITICAL RULES:\n"
            "1. The ONLY thing that should look broken, wrong, or anomalous in your output is "
            "whatever is DIRECTLY explained by the given root cause. Every other value (IP address, "
            "gateway, DNS, routes, services, etc.) must look completely normal and healthy.\n"
            "2. Do NOT invent unrelated problems, unrelated error messages, or unrelated broken "
            "values that are not caused by the stated root cause -- this misleads the trainee.\n"
            "3. Reuse the exact IP address, gateway, and other values given in the machine state "
            "below verbatim; do not invent new ones.\n"
            "4. Output ONLY the raw terminal output text, no explanation, no markdown."
        )
        user_prompt = (
            f"Machine state (reuse these exact values, they are already internally consistent): {state}\n"
            f"Ticket root cause (the ONLY thing that should appear broken, if relevant to this command): "
            f"{ticket.root_cause}\n"
            f"Command: {command}\n"
            f"Terminal output:"
        )
        output = provider.complete_text(system_prompt, user_prompt, max_tokens=500).strip()

    log = TerminalCommandLog(session_id=session.id, command=command, output=output, executed_at=datetime.utcnow())
    db.add(log)
    db.commit()
    db.refresh(log)
    return log