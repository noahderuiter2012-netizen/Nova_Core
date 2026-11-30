import html
import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
from difflib import SequenceMatcher
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

FEEDS = [
    ("BBC News", "https://feeds.bbci.co.uk/news/world/rss.xml"),
    ("BBC News Technology", "https://feeds.bbci.co.uk/news/technology/rss.xml"),
    ("BBC News Science and Environment", "https://feeds.bbci.co.uk/news/science_and_environment/rss.xml"),
    ("BBC News Business", "https://feeds.bbci.co.uk/news/business/rss.xml"),
    ("The Guardian", "https://www.theguardian.com/world/rss"),
    ("The Guardian Technology", "https://www.theguardian.com/technology/rss"),
    ("The Guardian Environment", "https://www.theguardian.com/environment/rss"),
    ("Deutsche Welle", "https://rss.dw.com/rdf/rss-en-world"),
    ("France 24", "https://www.france24.com/en/rss"),
    ("ABC News Australia", "https://www.abc.net.au/news/feed/51120/rss.xml"),
    ("CBC News", "https://www.cbc.ca/cmlink/rss-world"),
    ("Al Jazeera", "https://www.aljazeera.com/xml/rss/all.xml"),
    ("NHK World", "https://www3.nhk.or.jp/rss/news/cat0.xml"),
    ("Channel News Asia", "https://www.channelnewsasia.com/api/v1/rss-outbound-feed?_format=xml"),
    ("Sky News", "https://feeds.skynews.com/feeds/rss/world.xml"),
    ("Sky News Technology", "https://feeds.skynews.com/feeds/rss/technology.xml"),
    ("Radio France Internationale", "https://www.rfi.fr/en/rss"),
    ("Euronews", "https://www.euronews.com/rss?level=theme&name=news"),
    ("Euronews Business", "https://www.euronews.com/rss?level=theme&name=business"),
    ("South China Morning Post", "https://www.scmp.com/rss/91/feed"),
    ("The Straits Times", "https://www.straitstimes.com/news/world/rss.xml"),
]


def _local_name(tag):
    return tag.rsplit("}", 1)[-1].lower()


def _child_text(element, names):
    for child in list(element):
        if _local_name(child.tag) in names:
            if child.text:
                return child.text.strip()
            href = child.attrib.get("href")
            if href:
                return href.strip()
    return ""


def _clean(value):
    value = html.unescape(value or "")
    value = re.sub(r"<[^>]+>", " ", value)
    return re.sub(r"\s+", " ", value).strip()[:200]


def _read_feed(publisher, feed_url):
    request = urllib.request.Request(
        feed_url,
        headers={"User-Agent": "NovaGlobalNews/1.0"}
    )
    with urllib.request.urlopen(request, timeout=12) as response:
        payload = response.read(2_500_000)
    root = ET.fromstring(payload)
    entries = [node for node in root.iter() if _local_name(node.tag) in ("item", "entry")]
    results = []
    for entry in entries[:5]:
        title = _clean(_child_text(entry, {"title"}))
        link = _child_text(entry, {"link"})
        if not link:
            for node in entry.iter():
                if _local_name(node.tag) == "link" and node.attrib.get("href"):
                    link = node.attrib["href"]
                    break
        description = _clean(_child_text(entry, {"description", "summary", "encoded", "content"}))
        published = _clean(_child_text(entry, {"pubdate", "published", "updated", "date"}))
        if not title or not link.startswith("http"):
            continue
        domain = (urlparse(link).hostname or "").lower().removeprefix("www.")
        if domain:
            results.append({
                "publisher": publisher, "domain": domain, "title": title,
                "summary": description, "published": published, "url": link
            })
    return results


def _similar(a, b):
    left = set(re.findall(r"[a-z0-9]{3,}", a.lower()))
    right = set(re.findall(r"[a-z0-9]{3,}", b.lower()))
    overlap = len(left & right) / max(1, len(left | right))
    return overlap >= 0.38 or SequenceMatcher(None, a.lower(), b.lower()).ratio() >= 0.62


def _unique_candidates(items):
    groups = {}
    for item in items:
        domain = item["domain"]
        group = groups.setdefault(domain, [])
        if any(_similar(item["title"], old["title"]) for old in group):
            continue
        group.append(item)

    # Round-robin across publishers so the prompt is not dominated by the
    # first feeds in the list and includes a genuinely international spread.
    selected = []
    while len(selected) < 40 and any(groups.values()):
        for domain in list(groups):
            if groups[domain]:
                selected.append(groups[domain].pop(0))
                if len(selected) >= 40:
                    break
    return selected


def generate_global_news_briefing(client, model, previous_briefing=None):
    checked_at = datetime.now(ZoneInfo("Europe/Amsterdam")).isoformat(timespec="minutes")
    candidates = []
    successful_publishers = []
    feed_errors = []
    for publisher, feed_url in FEEDS:
        try:
            entries = _read_feed(publisher, feed_url)
            if entries:
                successful_publishers.append(publisher)
                candidates.extend(entries)
        except Exception as error:
            feed_errors.append(publisher + ": " + type(error).__name__)

    candidates = _unique_candidates(candidates)
    indexed = [{"id": i, **item} for i, item in enumerate(candidates, start=1)]
    if len(indexed) < 2:
        raise RuntimeError("Too few independent news feeds responded; no briefing was generated.")

    previous_headlines = []
    if previous_briefing:
        try:
            old = json.loads(previous_briefing)
            previous_headlines = [s.get("headline", "") for s in old.get("stories", []) if s.get("headline")][:12]
        except Exception:
            pass

    prompt = (
        "You are Nova's global editorial desk. Select only genuinely high-impact developments "
        "from these current RSS items. Cover world affairs, politics, science, technology and AI, "
        "cybersecurity, business, climate, public safety and culture. Do not force every category. "
        "Prefer major consequences over routine headlines. Never invent details, dates, source links "
        "or confirmation. Group reports about the same event. Do not repeat unchanged stories from "
        "the previous briefing; include them only for a material new development. Use only source IDs "
        "from the supplied items. Use at least two distinct publisher domains when available. If only "
        "one credible source reports a potentially major story, mark it developing. Return at most 6 "
        "stories. Output only the exact tagged format below, with no introduction or Markdown fences. "
        "If there are no qualifying stories, output NO_MAJOR_STORIES.\n"
        "STORY_START\nHEADLINE: ...\nWHAT_HAPPENED: ...\nWHY_IT_MATTERS: ...\nWHEN: ...\n"
        "SOURCE_IDS: 1, 4\nPRIORITY: high or critical\nSTATUS: corroborated or developing\nSTORY_END\n"
        "For major claims still unconfirmed, optionally add: "
        "UNCONFIRMED_START\nCLAIM: ...\nSOURCE_IDS: 2\nUNCONFIRMED_END\n\nINPUT:\n"
        + json.dumps({"previous_headlines": previous_headlines, "items": indexed}, ensure_ascii=False)
    )
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "You are a careful, non-sensational international news editor. Follow the tagged output format exactly."},
            {"role": "user", "content": prompt}
        ],
        temperature=0.2,
        max_completion_tokens=1200,
        extra_body={"reasoning_effort": "medium", "include_reasoning": False}
    )
    raw = response.choices[0].message.content or ""
    if not raw.strip():
        raise RuntimeError("The news editor returned an empty response.")

    def _field(block, name):
        match = re.search(r"^" + re.escape(name) + r"\s*:\s*(.*)$", block, re.IGNORECASE | re.MULTILINE)
        return match.group(1).strip() if match else ""

    stories_data = []
    for block in re.findall(r"STORY_START\s*(.*?)\s*STORY_END", raw, re.IGNORECASE | re.DOTALL)[:6]:
        stories_data.append({
            "headline": _field(block, "HEADLINE"),
            "what_happened": _field(block, "WHAT_HAPPENED"),
            "why_it_matters": _field(block, "WHY_IT_MATTERS"),
            "when": _field(block, "WHEN"),
            "source_ids": [int(x) for x in re.findall(r"\d+", _field(block, "SOURCE_IDS"))],
            "priority": _field(block, "PRIORITY").lower(),
            "status": _field(block, "STATUS").lower()
        })

    unconfirmed_data = []
    for block in re.findall(r"UNCONFIRMED_START\s*(.*?)\s*UNCONFIRMED_END", raw, re.IGNORECASE | re.DOTALL)[:4]:
        unconfirmed_data.append({
            "claim": _field(block, "CLAIM"),
            "source_ids": [int(x) for x in re.findall(r"\d+", _field(block, "SOURCE_IDS"))]
        })
    data = {"stories": stories_data, "unconfirmed": unconfirmed_data}
    if not stories_data and not unconfirmed_data and "NO_MAJOR_STORIES" not in raw.upper():
        print("News editor response preview:", raw[:900])
        raise RuntimeError("The news editor did not follow the required briefing format.")

    by_id = {item["id"]: item for item in indexed}

    def resolve_sources(source_ids):
        resolved, seen = [], set()
        for source_id in source_ids if isinstance(source_ids, list) else []:
            try:
                item = by_id.get(int(source_id))
            except (TypeError, ValueError):
                item = None
            if item and item["domain"] not in seen:
                seen.add(item["domain"])
                resolved.append(item)
        return resolved

    lines = ["# Nova — Global News Briefing", "Checked " + checked_at + " (Netherlands time)", ""]
    stories = []
    for story in data.get("stories", [])[:7]:
        if not isinstance(story, dict) or story.get("priority") not in ("high", "critical"):
            continue
        sources = resolve_sources(story.get("source_ids"))
        if not sources:
            continue
        corroborated = len(sources) >= 2
        status = "Corroborated by independent outlets" if corroborated else "Developing — only one independent outlet found"
        headline = _clean(story.get("headline", ""))
        what = _clean(story.get("what_happened", ""))
        why = _clean(story.get("why_it_matters", ""))
        when = _clean(story.get("when", "")) or "Timing not specified in the available reports"
        if not headline or not what:
            continue
        source_links = " · ".join("[" + x["publisher"] + "](" + x["url"] + ")" for x in sources)
        lines.extend([
            "## " + headline, "**Status:** " + status,
            "**What happened:** " + what,
            "**Why it matters:** " + (why or "The wider implications are still developing."),
            "**When:** " + when, "**Sources:** " + source_links, ""
        ])
        stories.append({"headline": headline, "status": "corroborated" if corroborated else "developing", "source_count": len(sources)})

    unconfirmed_lines = []
    for item in data.get("unconfirmed", [])[:4]:
        if not isinstance(item, dict):
            continue
        sources = resolve_sources(item.get("source_ids"))
        claim = _clean(item.get("claim", ""))
        if claim and sources:
            unconfirmed_lines.append(
                "- " + claim + " — not independently confirmed. Sources: " +
                " · ".join("[" + x["publisher"] + "](" + x["url"] + ")" for x in sources)
            )

    if stories:
        lines.append("## Unconfirmed or developing reports")
        lines.extend(unconfirmed_lines or ["No additional major unconfirmed claims were selected."])
        lines.extend(["", "**Editorial note:** This is not minute-by-minute coverage or a claim to monitor every publisher."])
        markdown = "\n".join(lines)
    elif unconfirmed_lines:
        markdown = "\n".join([
            "# Nova — Global News Briefing", "Checked " + checked_at + " (Netherlands time)", "",
            "No major development met the corroboration threshold. These claims remain unconfirmed:",
            *unconfirmed_lines, "", "This is not minute-by-minute coverage or a claim to monitor every publisher."
        ])
    else:
        markdown = "No major new development met Nova's significance and verification threshold in this check. Checked " + checked_at + " (Netherlands time)."

    return {
        "checked_at": checked_at, "markdown": markdown, "story_count": len(stories), "unconfirmed_count": len(unconfirmed_lines),
        "sources_checked": successful_publishers, "feed_errors": feed_errors, "stories": stories
    }
