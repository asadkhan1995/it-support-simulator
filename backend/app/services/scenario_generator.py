"""
Scenario Generator Engine.

Combines OS, topic, difficulty, department, and randomness into a prompt,
asks the active AI provider for a structured scenario + AI employee
persona, and persists it as a Scenario + Ticket + AIEmployee.
"""
import random
import uuid
from datetime import datetime

from sqlalchemy.orm import Session

from app.models.ai_employee import AIEmployee
from app.models.scenario import Scenario
from app.models.ticket import Ticket, TicketDifficulty, TicketPriority, TicketStatus, GameMode
from app.services.ai_provider import get_ai_provider

SUPPORTED_TOPICS = [
    "Windows 10", "Windows 11", "Windows Server", "Active Directory", "Azure AD",
    "Microsoft 365", "Outlook", "Teams", "Exchange", "OneDrive", "SharePoint",
    "Printers", "VPN", "DNS", "DHCP", "TCP/IP", "Networking", "WiFi", "Firewall",
    "Group Policy", "BitLocker", "Remote Desktop", "File Permissions", "Shared Drives",
    "Software Installation", "BSOD", "Hardware", "Laptop", "Desktop", "Monitor",
    "Docking Station", "USB", "Performance", "Viruses", "Email", "Browser",
    "Certificates", "PowerShell", "Command Prompt", "Linux", "MacOS",
]

OPERATING_SYSTEMS = ["Windows 10", "Windows 11", "Windows Server 2019", "Windows Server 2022", "macOS", "Ubuntu Linux"]

DEPARTMENTS = ["Finance", "HR", "Sales", "Marketing", "Engineering", "Legal", "Operations", "Executive", "IT"]

COMPANY_NAMES = [
    "Northwind Traders", "Globex Corporation", "Initech Solutions", "Acme Manufacturing",
    "Umbrella Logistics", "Stark Analytics", "Wayne Financial Group", "Hooli Systems",
    "Vandelay Industries", "Cyberdyne Retail",
]

PERSONALITIES = ["impatient", "friendly", "anxious", "confused", "condescending", "grateful", "panicked", "stoic"]

DIFFICULTY_TO_PRIORITY = {
    "easy": [TicketPriority.P4_LOW, TicketPriority.P3_MEDIUM],
    "medium": [TicketPriority.P3_MEDIUM, TicketPriority.P2_HIGH],
    "hard": [TicketPriority.P2_HIGH, TicketPriority.P1_CRITICAL],
    "expert": [TicketPriority.P1_CRITICAL, TicketPriority.P2_HIGH],
    "interview": [TicketPriority.P2_HIGH],
}

# Explicit, concrete guidance for each difficulty tier. Without this, the AI
# was only ever told a single vague word like "easy", and interpreted it
# loosely -- producing multi-cause, cross-system tickets even at the "easy"
# setting. This maps each level to the kind of ticket a real support desk
# would actually route to that skill tier.
DIFFICULTY_GUIDANCE = {
    "easy": (
        "This must be a LEVEL 1 HELP DESK ticket: a single-device, single-user issue with ONE "
        "clear, obvious root cause. It should be solvable by asking 1-2 clarifying questions and "
        "following 2-4 simple, well-known steps -- no deep networking, Active Directory, server, or "
        "infrastructure knowledge required. Good examples: forgotten password, printer showing "
        "offline, wrong Wi-Fi password saved, muted/wrong audio device selected, application needs "
        "reinstalling, mouse/keyboard not responding, monitor not detected, email app needs "
        "re-authentication. Do NOT involve domain controllers, DNS/DHCP infrastructure, network "
        "routing, servers, or multi-system root causes."
    ),
    "medium": (
        "This must be a LEVEL 1-2 ticket requiring a bit more diagnosis: there should be 2-3 "
        "plausible causes to rule out before finding the real one, but still scoped to a single "
        "user's device and its immediate configuration (e.g. local network settings, a single "
        "misconfigured application, a corrupted local profile). Some basic client-side networking "
        "or settings knowledge is fine, but avoid deep server/domain infrastructure issues."
    ),
    "hard": (
        "This is a LEVEL 2-3 ticket. It may involve infrastructure beyond the single device -- "
        "Active Directory, DNS/DHCP, shared network resources, permissions across systems, or "
        "server-side configuration -- requiring genuine multi-step diagnosis to isolate the cause."
    ),
    "expert": (
        "This is a LEVEL 3+ / senior engineer ticket: a non-obvious root cause requiring a chain of "
        "diagnostic steps across multiple systems, unusual edge cases, or subtle "
        "misconfigurations that are easy to misdiagnose."
    ),
    "interview": (
        "This is designed as a technical interview scenario: a well-defined, testable problem with "
        "a clear diagnostic path a candidate should be able to reason through methodically, "
        "demonstrating structured troubleshooting technique."
    ),
}


def _build_prompt(topic: str, os_name: str, difficulty: str, department: str, company: str) -> tuple[str, str]:
    system_prompt = (
        "You are a senior IT support training designer. You generate realistic, technically "
        "accurate helpdesk ticket scenarios for a training simulator, similar to real ServiceNow "
        "tickets combined with a believable end-user persona. Be specific and technically correct "
        "about root causes -- they must be solvable using real Windows/AD/networking troubleshooting "
        "steps. Do not reveal the root cause in the issue description; the trainee must diagnose it. "
        "You must strictly match the requested difficulty tier's scope -- do not make 'easy' tickets "
        "harder than specified, and do not make 'hard' tickets trivially easy."
    )
    difficulty_note = DIFFICULTY_GUIDANCE.get(difficulty, "")
    user_prompt = f"""
Generate one IT support training scenario as JSON with this exact structure:
{{
  "subject": "short ticket subject line",
  "issue_description": "2-4 sentences, written as if the end user is describing their problem in the ticket, NOT revealing the technical root cause",
  "root_cause": "the precise technical root cause the trainee must discover",
  "correct_resolution_steps": ["ordered list of 4-8 concrete troubleshooting/resolution steps"],
  "common_wrong_paths": ["2-4 plausible but incorrect or incomplete approaches a trainee might mistakenly take"],
  "random_events": ["0-3 optional complicating events that could occur mid-ticket, e.g. 'user's laptop battery dies', 'VPN drops again after fix'"],
  "employee": {{
    "name": "realistic full name",
    "age": integer between 22 and 63,
    "job_title": "realistic job title for the {department} department",
    "personality": "one of: {', '.join(PERSONALITIES)}",
    "mood": "current emotional state consistent with personality and issue severity",
    "technical_skill": integer 1-10,
    "patience_level": integer 1-10,
    "typing_speed": integer 1-10,
    "knowledge_level": integer 1-10,
    "frustration_level": integer 1-10
  }}
}}

Constraints:
- Topic: {topic}
- Operating system: {os_name}
- Difficulty: {difficulty}
- Difficulty tier requirements (MUST follow strictly): {difficulty_note}
- Department: {department}
- Company: {company}
- The scenario must be realistic and solvable through standard IT troubleshooting for this topic and OS.
""".strip()
    return system_prompt, user_prompt


def generate_scenario_and_ticket(
    db: Session,
    user_id: uuid.UUID,
    topic: str | None,
    operating_system: str | None,
    difficulty: str,
    game_mode: str,
    ai_provider_name: str | None,
) -> Ticket:
    topic = topic or random.choice(SUPPORTED_TOPICS)
    os_name = operating_system or random.choice(OPERATING_SYSTEMS)
    department = random.choice(DEPARTMENTS)
    company = random.choice(COMPANY_NAMES)

    provider = get_ai_provider(ai_provider_name)
    system_prompt, user_prompt = _build_prompt(topic, os_name, difficulty, department, company)
    data = provider.complete_json(system_prompt, user_prompt, max_tokens=1800)

    scenario = Scenario(
        title=data["subject"],
        topic=topic,
        operating_system=os_name,
        difficulty=difficulty,
        environment="corporate",
        root_cause=data["root_cause"],
        correct_resolution_steps=data.get("correct_resolution_steps", []),
        common_wrong_paths=data.get("common_wrong_paths", []),
        random_events=data.get("random_events", []),
        tags=[topic, os_name, difficulty],
        is_ai_generated=True,
        generation_seed={
            "topic": topic,
            "operating_system": os_name,
            "difficulty": difficulty,
            "department": department,
            "company": company,
        },
    )
    db.add(scenario)
    db.flush()

    priority = random.choice(DIFFICULTY_TO_PRIORITY.get(difficulty, [TicketPriority.P3_MEDIUM]))
    ticket_number = f"INC{datetime.utcnow().strftime('%y%m%d')}{random.randint(1000, 9999)}"

    employee_data = data.get("employee", {})

    ticket = Ticket(
        ticket_number=ticket_number,
        assigned_user_id=user_id,
        scenario_id=scenario.id,
        priority=priority,
        status=TicketStatus.NEW,
        difficulty=TicketDifficulty(difficulty),
        game_mode=GameMode(game_mode),
        company_name=company,
        department=department,
        requester_name=employee_data.get("name", "Jordan Employee"),
        asset_tag=f"AST-{random.randint(10000, 99999)}",
        operating_system=os_name,
        subject=data["subject"],
        issue_description=data["issue_description"],
        root_cause=data["root_cause"],
    )
    db.add(ticket)
    db.flush()

    ai_employee = AIEmployee(
        ticket_id=ticket.id,
        name=employee_data.get("name", "Jordan Employee"),
        age=int(employee_data.get("age", 35)),
        department=department,
        job_title=employee_data.get("job_title", "Staff Member"),
        personality=employee_data.get("personality", random.choice(PERSONALITIES)),
        mood=employee_data.get("mood", "neutral"),
        technical_skill=int(employee_data.get("technical_skill", 3)),
        patience_level=int(employee_data.get("patience_level", 5)),
        typing_speed=int(employee_data.get("typing_speed", 5)),
        knowledge_level=int(employee_data.get("knowledge_level", 3)),
        frustration_level=int(employee_data.get("frustration_level", 2)),
        avatar_seed=str(uuid.uuid4()),
    )
    db.add(ai_employee)
    db.commit()
    db.refresh(ticket)
    return ticket