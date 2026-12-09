from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from app.db.models import Feedback, NewsSource
from app.repositories.dashboard import DashboardRepository
from app.services.profile import require_profile, DomainError
from app.services.ranking import category_weights, rank_articles
from app.integrations.news_provider import FEEDS, fetch_feed


def get_news(session):
    repo = DashboardRepository(session)
    profile = require_profile(repo)
    feedback = repo.feedback()
    weights = category_weights(profile.interests, feedback)
    reactions = {reaction.article_id: reaction.value for reaction, _ in feedback}
    sources = [
        {
            "category": state.category,
            "checked_at": state.checked_at,
            "last_success": state.last_success,
            "error": state.error,
        }
        for state in repo.source_states()
    ]
    return {
        "articles": rank_articles(repo.articles(), weights, reactions),
        "weights": weights,
        "sources": sources,
        "feedback_count": len(feedback),
    }


def refresh_news(session):
    # Network I/O is outside the database write transaction.
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(fetch_feed, FEEDS))
    repo = DashboardRepository(session)
    require_profile(repo, lock=True)
    states = {state.category: state for state in repo.source_states()}
    now = datetime.now(timezone.utc)
    for category, items, error in results:
        state = states.get(category)
        if state is None:
            state = repo.add(NewsSource(category=category))
        state.checked_at, state.error = now, error
        if not error:
            state.last_success = now
            for item in items:
                repo.save_article(item)
    session.commit()
    return get_news(session)


def set_feedback(session, article_id, value):
    repo = DashboardRepository(session)
    require_profile(repo, lock=True)
    if not repo.article(article_id):
        raise DomainError("Новость не найдена", 404)
    reaction = repo.reaction(article_id)
    if value == 0:
        if reaction:
            session.delete(reaction)
    elif reaction:
        reaction.value = value
    else:
        repo.add(Feedback(profile_id=1, article_id=article_id, value=value))
    session.commit()
    return get_news(session)


def reset_adaptation(session):
    repo = DashboardRepository(session)
    require_profile(repo, lock=True)
    repo.reset_feedback()
    session.commit()
    return get_news(session)
