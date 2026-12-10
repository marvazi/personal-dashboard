from datetime import date
from pydantic import BaseModel, Field, StrictBool, field_validator
from app.core.catalog import CATEGORIES, today


class ProfileInput(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    birth_date: date
    interests: list[str] = Field(max_length=6)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value):
        if any(ord(char) < 32 or ord(char) == 127 for char in value):
            raise ValueError("Имя не должно содержать управляющие символы")
        if not value.strip():
            raise ValueError("Укажите имя")
        return value.strip()

    @field_validator("birth_date")
    @classmethod
    def valid_birth_date(cls, value):
        if value > today() or value < date(1900, 1, 1):
            raise ValueError(
                "Дата рождения должна быть между 01.01.1900 и сегодняшним днём"
            )
        return value

    @field_validator("interests")
    @classmethod
    def valid_interests(cls, value):
        if any(item not in CATEGORIES for item in value):
            raise ValueError("Неизвестный интерес")
        return list(dict.fromkeys(value))


class HabitInput(BaseModel):
    title: str = Field(min_length=1, max_length=100)

    @field_validator("title")
    @classmethod
    def clean_title(cls, value):
        if any(ord(char) < 32 or ord(char) == 127 for char in value):
            raise ValueError("Название не должно содержать управляющие символы")
        if not value.strip():
            raise ValueError("Введите название привычки")
        return value.strip()


class CompletionInput(BaseModel):
    day: date
    completed: StrictBool


class FeedbackInput(BaseModel):
    value: int = Field(strict=True, ge=-1, le=1)
