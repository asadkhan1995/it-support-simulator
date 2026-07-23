"""
Seeds baseline achievements. Run with: python -m app.db.seed
"""
from app.db.session import SessionLocal
from app.models.gamification import Achievement

DEFAULT_ACHIEVEMENTS = [
    ("first_ticket", "First Contact", "Resolve your first ticket.", "trophy", 50, 25),
    ("streak_7", "Week Warrior", "Log in 7 days in a row.", "flame", 100, 50),
    ("perfect_score", "Flawless Fix", "Score 100 overall on a ticket.", "star", 150, 75),
    ("bsod_slayer", "BSOD Slayer", "Resolve 10 BSOD-related tickets.", "skull", 200, 100),
    ("network_ninja", "Network Ninja", "Resolve 10 networking tickets.", "wifi", 200, 100),
    ("ad_admin", "Directory Master", "Resolve 10 Active Directory tickets.", "server", 200, 100),
    ("speed_demon", "Speed Demon", "Resolve a P1 ticket in under 5 minutes.", "zap", 250, 125),
    ("interview_ready", "Interview Ready", "Complete an Interview Mode ticket with a score above 90.", "briefcase", 300, 150),
]


def seed():
    db = SessionLocal()
    try:
        for code, name, description, icon, xp, coins in DEFAULT_ACHIEVEMENTS:
            if not db.query(Achievement).filter(Achievement.code == code).first():
                db.add(
                    Achievement(
                        code=code, name=name, description=description, icon=icon, xp_reward=xp, coin_reward=coins
                    )
                )
        db.commit()
        print(f"Seeded {len(DEFAULT_ACHIEVEMENTS)} achievements.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
