from datetime import datetime
from zoneinfo import ZoneInfo

CATEGORIES = {
    "technology": "Технологии",
    "science": "Наука",
    "business": "Бизнес",
    "health": "Здоровье",
    "culture": "Культура",
    "world": "Мир",
}


def today():
    return datetime.now(ZoneInfo("Europe/Moscow")).date()
