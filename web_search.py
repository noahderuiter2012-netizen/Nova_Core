"""Live web search for Nova.

Search results are treated as untrusted reference data. This module never
fetches arbitrary URLs supplied by a user or executes page-provided content.
"""
from __future__ import annotations

import re
from urllib.parse import urlparse


_SEARCH_PATTERNS = (
    r"\b(search(?:\s+the\s+web)?\s+for|look\s+up|find\s+online|"
    r"browse\s+for|research|google)\b",
    r"\b(latest|current|currently|today|tonight|this\s+week|recent|"
    r"newest|up\s+to\s+date|right\s+now|live|price|cost|release\s+date|"
    r"version|availability|weather|forecast|breaking\s+news)\b",
    r"\bwhat\s+happened\s+today\b",
)

_COMMAND_PREFIX = re.compile(
    r"^\s*(?:please\s+)?(?:search(?:\s+the\s+web)?\s+for|"
    r"look\s+up|find\s+online|browse\s+for|research|google)\s*[:,-]?\s*",
    re.IGNORECASE,
)


def should_search_web(message: str) -> bool:
    """Return True for explicit searches and questions likely to need fresh facts."""
    text = (message or "").strip()
    if not text:
        return False
    return any(re.search(pattern, text, re.IGNORECASE) for pattern in _SEARCH_PATTERNS)


def extract_search_query(message: str) -> str:
    """Remove a search command prefix and bound the query sent to the provider."""
    query = _COMMAND_PREFIX.sub("", (message or "").strip())
    return query[:300].strip()


def format_search_context(results: list[dict]) -> str:
    """Format a small, bounded set of results for the model as untrusted evidence."""
    blocks = []
    for index, result in enumerate(results[:6], start=1):
        title = str(result.get("title", "")).replace("\n", " ").strip()[:200]
        snippet = str(result.get("snippet", "")).replace("\n", " ").strip()[:700]
        url = str(result.get("url", "")).strip()
        if not title or not url:
            continue
        blocks.append(
            f"[{index}] {title}\nURL: {url}\nSnippet: {snippet}"
        )
    return "\n\n".join(blocks)


def search_web(query: str, max_results: int = 6) -> dict:
    """Search the public web using DDGS; return safe, bounded result metadata."""
    query = (query or "").strip()[:300]
    if len(query) < 2:
        return {"query": query, "results": [], "error": "Search query is too short."}

    try:
        from ddgs import DDGS

        raw_results = DDGS(timeout=12).text(
            query,
            max_results=max(1, min(int(max_results), 6)),
            safesearch="moderate",
        )
        results = []
        seen_urls = set()
        for item in raw_results:
            title = str(item.get("title") or "").strip()
            url = str(item.get("href") or item.get("url") or "").strip()
            snippet = str(item.get("body") or item.get("snippet") or "").strip()
            parsed = urlparse(url)
            if (
                not title
                or parsed.scheme != "https"
                or not parsed.hostname
                or url in seen_urls
            ):
                continue
            seen_urls.add(url)
            results.append({
                "title": title[:200],
                "url": url[:1000],
                "snippet": snippet[:700],
            })
            if len(results) >= max(1, min(int(max_results), 6)):
                break

        return {"query": query, "results": results, "error": None}

    except Exception as error:
        # Keep provider details out of the user-facing response and logs.
        print("Web search error:", type(error).__name__)
        return {
            "query": query,
            "results": [],
            "error": "The live search provider is temporarily unavailable.",
        }
