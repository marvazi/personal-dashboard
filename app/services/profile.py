from datetime import date
from app.core.catalog import CATEGORIES, today
from app.repositories.dashboard import DashboardRepository


class DomainError(Exception):
    def __init__(self, message, status=400):
        self.message = message
        self.status = status


def age_at(born: date, day: date) -> int:
    return day.year - born.year - ((day.month, day.day) < (born.month, born.day))


def zodiac(born: date) -> str:
    boundaries = [
        (1, 20, "Водолей"),
        (2, 19, "Рыбы"),
        (3, 21, "Овен"),
        (4, 20, "Телец"),
        (5, 21, "Близнецы"),
        (6, 21, "Рак"),
        (7, 23, "Лев"),
        (8, 23, "Дева"),
        (9, 23, "Весы"),
        (10, 23, "Скорпион"),
        (11, 22, "Стрелец"),
        (12, 22, "Козерог"),
    ]
    result = "Козерог"
    for month, day, sign in boundaries:
        if (born.month, born.day) >= (month, day):
            result = sign
    return result


def require_profile(repo, lock=False):
    profile = repo.profile(lock=lock)
    if profile is None:
        raise DomainError("База не подготовлена. Выполните alembic upgrade head", 503)
    return profile


def get_profile(session):
    profile = require_profile(DashboardRepository(session))
    return {
        "name": profile.name,
        "birth_date": profile.birth_date,
        "interests": profile.interests,
        "age": age_at(profile.birth_date, today()) if profile.birth_date else None,
        "zodiac": zodiac(profile.birth_date) if profile.birth_date else None,
        "today": today(),
        "categories": CATEGORIES,
    }


def update_profile(session, data):
    profile = require_profile(DashboardRepository(session), lock=True)
    profile.name, profile.birth_date, profile.interests = (
        data.name,
        data.birth_date,
        data.interests,
    )
    session.commit()
    return get_profile(session)
