from datetime import date
from sqlalchemy import select, delete, func
from sqlalchemy.orm import Session
from app.db.models import (
    Profile,
    Habit,
    Completion,
    Article,
    Feedback,
    DailyEntertainment,
    NewsSource,
)


class DashboardRepository:
    def __init__(self, session: Session):
        self.session = session

    def profile(self, lock=False):
        query = select(Profile).where(Profile.id == 1)
        if lock:
            query = query.with_for_update()
        return self.session.scalar(query)

    def habits(self):
        return self.session.scalars(
            select(Habit).where(Habit.profile_id == 1).order_by(Habit.id)
        ).all()

    def habit(self, habit_id):
        return self.session.scalar(
            select(Habit).where(Habit.id == habit_id, Habit.profile_id == 1)
        )

    def completions(self, start, end):
        return self.session.scalars(
            select(Completion)
            .join(Habit)
            .where(
                Habit.profile_id == 1, Completion.day >= start, Completion.day <= end
            )
        ).all()

    def completion(self, habit_id, day):
        return self.session.scalar(
            select(Completion).where(
                Completion.habit_id == habit_id, Completion.day == day
            )
        )

    def delete_habit(self, habit):
        self.session.execute(delete(Completion).where(Completion.habit_id == habit.id))
        self.session.delete(habit)

    def articles(self):
        # Bounded candidate pool prevents old news from permanently dominating.
        return self.session.scalars(
            select(Article)
            .order_by(Article.published_at.desc().nullslast(), Article.id.desc())
            .limit(180)
        ).all()

    def article(self, article_id):
        return self.session.get(Article, article_id)

    def feedback(self):
        return self.session.execute(
            select(Feedback, Article.categories)
            .join(Article)
            .where(Feedback.profile_id == 1)
        ).all()

    def reaction(self, article_id):
        return self.session.scalar(
            select(Feedback).where(
                Feedback.profile_id == 1, Feedback.article_id == article_id
            )
        )

    def reset_feedback(self):
        self.session.execute(delete(Feedback).where(Feedback.profile_id == 1))

    def daily(self, day):
        return self.session.scalar(
            select(DailyEntertainment).where(
                DailyEntertainment.profile_id == 1, DailyEntertainment.day == day
            )
        )

    def source_states(self):
        return self.session.scalars(
            select(NewsSource).order_by(NewsSource.category)
        ).all()

    def save_article(self, item):
        article = self.session.scalar(select(Article).where(Article.url == item["url"]))
        if article:
            article.categories = sorted(set(article.categories + item["categories"]))
            article.title = item["title"]
            article.fetched_at = item["fetched_at"]
            if item["published_at"]:
                article.published_at = item["published_at"]
        else:
            self.session.add(Article(**item))

    def add(self, entity):
        self.session.add(entity)
        self.session.flush()
        return entity
