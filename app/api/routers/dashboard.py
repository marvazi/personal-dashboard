from datetime import date
from typing import Annotated
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.session import get_session
from app.api.schemas.dashboard import (
    ProfileInput,
    HabitInput,
    CompletionInput,
    FeedbackInput,
)
from app.services import profile, habits, news, entertainment

router = APIRouter(prefix="/api")
DB = Annotated[Session, Depends(get_session)]


@router.get("/profile", tags=["Profile"])
def read_profile(db: DB):
    return profile.get_profile(db)


@router.put("/profile", tags=["Profile"])
def save_profile(data: ProfileInput, db: DB):
    return profile.update_profile(db, data)


@router.get("/habits", tags=["Habits"])
def read_habits(day: date, db: DB):
    return habits.get_habits(db, day)


@router.post("/habits", status_code=201, tags=["Habits"])
def add_habit(data: HabitInput, db: DB):
    return habits.create_habit(db, data)


@router.put("/habits/{habit_id}/completion", tags=["Habits"])
def complete(habit_id: int, data: CompletionInput, db: DB):
    return habits.set_completion(db, habit_id, data)


@router.delete("/habits/{habit_id}", tags=["Habits"])
def delete_habit(habit_id: int, db: DB):
    return habits.remove_habit(db, habit_id)


@router.get("/news", tags=["News"])
def read_news(db: DB):
    return news.get_news(db)


@router.post("/news/refresh", tags=["News"])
def refresh_news(db: DB):
    return news.refresh_news(db)


@router.put("/news/{article_id}/feedback", tags=["News"])
def feedback(article_id: int, data: FeedbackInput, db: DB):
    return news.set_feedback(db, article_id, data.value)


@router.delete("/news/adaptation", tags=["News"])
def reset_news(db: DB):
    return news.reset_adaptation(db)


@router.get("/entertainment", tags=["Entertainment"])
def read_entertainment(day: date, db: DB):
    return entertainment.get_entertainment(db, day)


@router.post("/entertainment/card", tags=["Entertainment"])
def draw_card(day: date, db: DB):
    return entertainment.draw(db, day, "card")


@router.post("/entertainment/dice", tags=["Entertainment"])
def roll_dice(day: date, db: DB):
    return entertainment.draw(db, day, "dice")
