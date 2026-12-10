from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlparse, urlunparse
from xml.etree import ElementTree
import httpx
import re

FEEDS = {
    "technology": "https://feeds.bbci.co.uk/news/technology/rss.xml",
    "science": "https://feeds.bbci.co.uk/news/science_and_environment/rss.xml",
    "business": "https://feeds.bbci.co.uk/news/business/rss.xml",
    "health": "https://feeds.bbci.co.uk/news/health/rss.xml",
    "culture": "https://feeds.bbci.co.uk/news/entertainment_and_arts/rss.xml",
    "world": "https://feeds.bbci.co.uk/news/world/rss.xml",
}


def parse_feed(content, category):
    if (
        len(content) > 2_000_000
        or b"<!DOCTYPE" in content.upper()
        or b"<!ENTITY" in content.upper()
    ):
        raise ValueError("Unsupported feed")
    root = ElementTree.fromstring(content)
    items = []
    for entry in root.findall("./channel/item")[:30]:
        title = re.sub(r"[\x00-\x1f\x7f]", " ", entry.findtext("title") or "").strip()
        url = (entry.findtext("link") or "").strip()
        try:
            parsed = urlparse(url)
            # Validate malformed brackets, ports and credentials per item, not per feed.
            _ = parsed.port
            if parsed.username is not None or parsed.password is not None:
                continue
        except ValueError:
            continue
        if (
            not title
            or parsed.scheme not in {"http", "https"}
            or not parsed.hostname
            or len(url) > 2000
        ):
            continue
        # Remove feed tracking parameters; BBC article identity is in the path.
        url = urlunparse(parsed._replace(query="", fragment=""))
        published = None
        try:
            published = parsedate_to_datetime(entry.findtext("pubDate") or "")
            if published.tzinfo is None:
                published = published.replace(tzinfo=timezone.utc)
        except (ValueError, TypeError, OverflowError):
            pass
        items.append(
            {
                "title": title[:500],
                "url": url,
                "source": "BBC News",
                "categories": [category],
                "published_at": published,
                "fetched_at": datetime.now(timezone.utc),
            }
        )
    if not items:
        raise ValueError("Empty feed")
    return items


def fetch_feed(category):
    try:
        with httpx.Client(
            timeout=httpx.Timeout(8, connect=4), follow_redirects=True
        ) as client:
            with client.stream(
                "GET", FEEDS[category], headers={"User-Agent": "PersonalDashboard/1.0"}
            ) as response:
                response.raise_for_status()
                content = bytearray()
                for chunk in response.iter_bytes():
                    content.extend(chunk)
                    if len(content) > 2_000_000:
                        raise ValueError("Feed too large")
        return category, parse_feed(bytes(content), category), None
    except (httpx.HTTPError, ValueError, ElementTree.ParseError):
        return category, [], "Источник временно недоступен. Попробуйте обновить позже."
