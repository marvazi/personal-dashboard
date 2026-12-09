import hashlib
import secrets
from app.db.models import DailyEntertainment
from app.repositories.dashboard import DashboardRepository
from app.services.profile import require_profile, zodiac

AFFIRMATIONS = [
    "Маленький шаг сегодня — уже движение вперёд.",
    "Можно двигаться в своём темпе и всё равно прийти к цели.",
    "Я могу выбрать одну важную вещь и уделить ей внимание.",
    "Отдых — часть пути, а не награда за усталость.",
    "Необязательно делать идеально, чтобы сделать хорошо.",
    "Сегодня есть место для любопытства и новых попыток.",
]
HOROSCOPES = [
    "Выберите одну задачу, которую давно откладывали. Начните с самого простого действия и оставьте время на приятный разговор.",
    "Попробуйте посмотреть на привычный маршрут по-новому. Небольшое изменение планов может подарить хорошую идею.",
    "День для спокойного темпа. Завершите одно небольшое дело и не забудьте заметить собственный прогресс.",
    "Уделите внимание людям рядом. Вопрос, заданный с интересом, может стать началом полезного разговора.",
]
CARDS = [
    {
        "name": "Шут",
        "symbol": "✦",
        "meaning": "Любопытство и начало. Какой небольшой эксперимент вы готовы попробовать?",
    },
    {
        "name": "Маг",
        "symbol": "✧",
        "meaning": "Инициатива и навыки. Какой уже знакомый инструмент поможет сделать следующий шаг?",
    },
    {
        "name": "Звезда",
        "symbol": "★",
        "meaning": "Надежда и перспектива. Вспомните, что даёт вам вдохновение.",
    },
    {
        "name": "Солнце",
        "symbol": "☀",
        "meaning": "Ясность и радость. Заметьте одну хорошую вещь, которая уже есть в вашем дне.",
    },
    {
        "name": "Отшельник",
        "symbol": "☾",
        "meaning": "Пауза и размышление. Дайте себе несколько минут без внешнего шума.",
    },
    {
        "name": "Сила",
        "symbol": "∞",
        "meaning": "Терпение и устойчивость. Где мягкость поможет больше, чем спешка?",
    },
    {
        "name": "Мир",
        "symbol": "◎",
        "meaning": "Завершение и целостность. Какое небольшое дело можно довести до конца?",
    },
]


def get_entertainment(session, day):
    repo = DashboardRepository(session)
    profile = require_profile(repo)
    daily = repo.daily(day)
    seed = int(hashlib.sha256(f"{day}:1".encode()).hexdigest(), 16)
    sign = zodiac(profile.birth_date) if profile.birth_date else None
    sign_seed = int(hashlib.sha256(f"{day}:{sign}".encode()).hexdigest(), 16)
    return {
        "day": day,
        "affirmation": AFFIRMATIONS[seed % len(AFFIRMATIONS)],
        "zodiac": sign,
        "horoscope": HOROSCOPES[sign_seed % len(HOROSCOPES)] if sign else None,
        "card": CARDS[daily.card_index]
        if daily and daily.card_index is not None
        else None,
        "dice": daily.dice if daily else None,
        "rolls": daily.rolls if daily else 0,
    }


def draw(session, day, kind):
    repo = DashboardRepository(session)
    require_profile(repo, lock=True)
    daily = repo.daily(day)
    if not daily:
        daily = repo.add(DailyEntertainment(profile_id=1, day=day))
    if kind == "card" and daily.card_index is None:
        daily.card_index = secrets.randbelow(len(CARDS))
    if kind == "dice":
        daily.dice = secrets.randbelow(6) + 1
        daily.rolls += 1
    session.commit()
    return get_entertainment(session, day)
