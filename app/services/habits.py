import calendar
from datetime import date
from app.db.models import Habit, Completion
from app.repositories.dashboard import DashboardRepository
from app.services.profile import require_profile, DomainError


def get_habits(session, day):
    repo = DashboardRepository(session)
    start = day.replace(day=1)
    end = day.replace(day=calendar.monthrange(day.year, day.month)[1])
    marks = repo.completions(start, end)
    completed = {m.habit_id for m in marks if m.day == day}
    counts = {}
    for mark in marks:
        key = mark.day.isoformat()
        counts[key] = counts.get(key, 0) + 1
    habits = repo.habits()
    return {
        "day": day,
        "habits": [
            {"id": h.id, "title": h.title, "completed": h.id in completed}
            for h in habits
        ],
        "history": counts,
        "total": len(habits),
    }


def create_habit(session, data):
    repo = DashboardRepository(session)
    require_profile(repo, lock=True)
    if len(repo.habits()) >= 30:
        raise DomainError("Максимум 30 привычек в демонстрационной версии")
    habit = repo.add(Habit(profile_id=1, title=data.title))
    session.commit()
    return {"id": habit.id, "title": habit.title}


def set_completion(session, habit_id, data):
    repo = DashboardRepository(session)
    require_profile(repo, lock=True)
    if not repo.habit(habit_id):
        raise DomainError("Привычка не найдена", 404)
    mark = repo.completion(habit_id, data.day)
    if data.completed and not mark:
        repo.add(Completion(habit_id=habit_id, day=data.day))
    elif not data.completed and mark:
        session.delete(mark)
    session.commit()
    return {"ok": True}


def remove_habit(session, habit_id):
    repo = DashboardRepository(session)
    require_profile(repo, lock=True)
    habit = repo.habit(habit_id)
    if not habit:
        raise DomainError("Привычка не найдена", 404)
    repo.delete_habit(habit)
    session.commit()
    return {"ok": True}
