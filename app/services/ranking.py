from datetime import datetime, timezone
from app.core.catalog import CATEGORIES


def category_weights(interests, feedback):
    raw = {key: 0 for key in CATEGORIES}
    for reaction, categories in feedback:
        for category in set(categories):
            if category in raw:
                raw[category] += reaction.value
    return {
        key: {
            "interest": 3 if key in interests else 0,
            "feedback": max(-3, min(3, raw[key])),
            "raw_feedback": raw[key],
            "total": (3 if key in interests else 0) + max(-3, min(3, raw[key])),
        }
        for key in CATEGORIES
    }


def rank_articles(articles, weights, reactions):
    result = []
    for article in articles:
        parts = [
            {"category": key, "label": CATEGORIES[key], **weights[key]}
            for key in article.categories
            if key in weights
        ]
        score = sum(part["total"] for part in parts)
        result.append(
            {
                "id": article.id,
                "title": article.title,
                "url": article.url,
                "source": article.source,
                "published_at": article.published_at,
                "categories": article.categories,
                "score": score,
                "reasons": parts,
                "feedback": reactions.get(article.id, 0),
            }
        )

    def sort_key(article):
        published = article["published_at"]
        if published and published.tzinfo is None:
            published = published.replace(tzinfo=timezone.utc)
        return (
            -article["score"],
            -(published.timestamp() if published else 0),
            -article["id"],
        )

    return sorted(result, key=sort_key)
