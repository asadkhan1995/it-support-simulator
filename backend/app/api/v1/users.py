from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.user import UserOut

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.get("/leaderboard", response_model=list[UserOut])
def leaderboard(db: Session = Depends(get_db), limit: int = 50):
    return db.query(User).order_by(User.xp.desc()).limit(limit).all()
