"""Live web search and safe webpage reading for Nova.

Search results and fetched page text are untrusted reference data. This module
only fetches HTTPS URLs returned by the search provider, blocks private-network
destinations, limits redirects/time/bytes, and never executes page content.
"""
from __future__ import annotations

import html
import ipaddress
import re
import socket
from html.parser import HTMLParser
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener


_SEARCH_PATTERNS = (
    r"\\b(search(?:\\s+the\\s+web)?\\s+for|look\\s+up|find\\s+online|"
    r"browse\\s+for|research|google)\\b",
    r"\\b(latest|current|currently|today|tonight|this\\s+week|recent|"
    r"newest|up\\s+to\\s+date|right\\s+now|live|price|cost|release\\s+date|"
    r"version|availability|weather|forecast|breaking\\s+news)\\b",
    r"\\bwhat\\s+happened\\s+today\\b",
)

_COMMAND_PREFIX = re.compile(
    r"^\\s*(?:please\\s+)?(?:search(?:\\s+the\\s+web)?\\s+for|"
    r"look\\s+up|find\\s+online|browse\\s+for|research|google)\\s*[:,-]?\\s*",
    re.IGNORECASE,
)

MAX_PAGE_BYTES = 1_500_000
MAX_PAGE_CHARS = 7_000
MAX_PAGES = 3
FETCH_TIMEOUT_SECONDS = 10
_BLOCKED_TAGS = {"script", "style", "noscript", "svg", "header", "footer", "nav", "form"}


class _ReadableHTML(HTMLParser):
    """Extract visible page text while skipping non-content elements."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip_depth = 0
        self.title_depth = 0
        self.title_parts = []
        self.text_parts = []

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in _BLOCKED_TAGS:
            self.skip_depth += 1
        if tag == "title":
            self.title_depth += 1
        if tag in {"p", "div", "article", "section", "li", "h1", "h2", "h3", "br"}:
            self.text_parts.append("\\n")

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in _BLOCKED_TAGS and self.skip_depth:
            self.skip_depth -= 1
        if tag == "title" and self.title_depth:
            self.title_depth -= 1
        if tag in {"p", "div", "article", "section", "li", "h1", "h2", "h3"}:
            self.text_parts.append("\\n")

    def handle_data(self, data):
        if self.title_depth and not self.skip_depth:
            self.title_parts.append(data)
        if not self.skip_depth:
            clean = data.strip()
            if clean:
                self.text_parts.append(clean)


def _validate_public_https_url(url: str) -> None:
    """Reject non-HTTPS URLs and hosts resolving to non-public IP addresses."""
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Only public HTTPS webpages can be fetched.")
    if parsed.port not in (None, 443):
        raise ValueError("Non-standard ports are not allowed.")
    host = parsed.hostname.rstrip(".")
    if host.lower() in {"localhost", "localhost.localdomain"}:
        raise ValueError("Local destinations are not allowed.")
    try:
        addresses = {item[4][0] for item in socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)}
    except OSError as exc:
        raise ValueError("The webpage host could not be resolved.") from exc
    if not addresses:
        raise ValueError("The webpage host could not be resolved.")
    for address in addresses:
        ip = ipaddress.ip_address(address.split("%", 1)[0])
        if not ip.is_global:
            raise ValueError("Private or reserved network destinations are not allowed.")


class _SafeRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _validate_public_https_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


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
    """Format a small, bounded set of search results as untrusted evidence."""
    blocks = []
    for index, result in enumerate(results[:6], start=1):
        title = str(result.get("title", "")).replace("\\n", " ").strip()[:200]
        snippet = str(result.get("snippet", "")).replace("\\n", " ").strip()[:700]
        url = str(result.get("url", "")).strip()
        if not title or not url:
            continue
        blocks.append(f"[{index}] {title}\\nURL: {url}\\nSnippet: {snippet}")
    return "\\n\\n".join(blocks)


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
        print("Web search error:", type(error).__name__)
        return {
            "query": query,
            "results": [],
            "error": "The live search provider is temporarily unavailable.",
        }


def read_webpage(url: str) -> dict:
    """Fetch and extract readable text from one public HTTPS search-result URL."""
    try:
        _validate_public_https_url(url)
        opener = build_opener(_SafeRedirectHandler())
        request = Request(
            url,
            headers={
                "User-Agent": "NovaResearchBot/1.0 (+web research)",
                "Accept": "text/html,application/xhtml+xml",
            },
        )
        with opener.open(request, timeout=FETCH_TIMEOUT_SECONDS) as response:
            final_url = response.geturl()
            _validate_public_https_url(final_url)
            content_type = response.headers.get("Content-Type", "").lower()
            if "text/html" not in content_type and "application/xhtml+xml" not in content_type:
                return {"url": url, "error": "The page is not HTML.", "title": "", "text": ""}
            body = response.read(MAX_PAGE_BYTES + 1)
            if len(body) > MAX_PAGE_BYTES:
                body = body[:MAX_PAGE_BYTES]
            charset = response.headers.get_content_charset() or "utf-8"
            source = body.decode(charset, errors="replace")
            parser = _ReadableHTML()
            parser.feed(source)
            title = re.sub(r"\\s+", " ", html.unescape(" ".join(parser.title_parts))).strip()[:200]
            text = re.sub(r"[ \\t]+", " ", " ".join(parser.text_parts))
            text = re.sub(r"\\n\\s*\\n+", "\\n", text).strip()
            return {
                "url": final_url,
                "title": title or urlparse(final_url).hostname or "Webpage",
                "text": text[:MAX_PAGE_CHARS],
                "error": None if text else "No readable page text was found.",
            }
    except Exception as error:
        print("Webpage read error:", type(error).__name__)
        return {
            "url": url,
            "title": "",
            "text": "",
            "error": "The webpage could not be safely retrieved.",
        }


def read_search_result_pages(results: list[dict], max_pages: int = MAX_PAGES) -> list[dict]:
    """Read up to three search-result pages; page contents remain untrusted data."""
    pages = []
    seen = set()
    for result in results[:max_pages]:
        url = str(result.get("url", "")).strip()
        if not url or url in seen:
            continue
        seen.add(url)
        page = read_webpage(url)
        if page.get("text"):
            pages.append(page)
    return pages


def format_page_context(pages: list[dict]) -> str:
    """Format extracted page text for the model with stable numbered references."""
    blocks = []
    for index, page in enumerate(pages[:MAX_PAGES], start=1):
        title = str(page.get("title", "Webpage")).replace("\\n", " ")[:200]
        url = str(page.get("url", ""))[:1000]
        text = str(page.get("text", ""))[:MAX_PAGE_CHARS]
        if title and url and text:
            blocks.append(f"[P{index}] {title}\\nURL: {url}\\nPage text (untrusted):\\n{text}")
    return "\\n\\n".join(blocks)
