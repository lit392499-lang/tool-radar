"""公开数据源采集模块（纯标准库，支持离线演示数据）。"""

from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

from .models import ToolItem

USER_AGENT = "ToolRadar/0.1 (+https://github.com/local/tool-radar)"


def _http_get_json(
    url: str, timeout: int = 15, extra_headers: Dict[str, str] | None = None
) -> Dict[str, Any]:
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
    }
    if extra_headers:
        headers.update(extra_headers)
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _http_get_text(url: str, timeout: int = 15) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def fetch_github_search(source: Dict[str, Any], lookback_days: int) -> List[ToolItem]:
    query = source["query"]
    if source.get("use_date_filter", False):
        since = (datetime.now(timezone.utc) - timedelta(days=lookback_days)).strftime(
            "%Y-%m-%d"
        )
        query = f"{query} pushed:>={since}"
    params = urllib.parse.urlencode(
        {
            "q": query,
            "sort": source.get("sort", "updated"),
            "order": "desc",
            "per_page": int(source.get("per_page", 15)),
        }
    )
    url = f"https://api.github.com/search/repositories?{params}"
    headers: Dict[str, str] = {"Accept": "application/vnd.github+json"}
    gh_token = os.getenv("GITHUB_TOKEN", "").strip()
    if gh_token:
        headers["Authorization"] = f"Bearer {gh_token}"
    data = _http_get_json(url, extra_headers=headers)

    items: List[ToolItem] = []
    for repo in data.get("items", []):
        topics = repo.get("topics") or []
        lang = repo.get("language")
        tags = list(topics[:5])
        if lang and lang.lower() not in [t.lower() for t in tags]:
            tags.append(lang)
        items.append(
            ToolItem(
                source_id=source["id"],
                source_name=source["name"],
                external_id=str(repo["id"]),
                title=repo["full_name"],
                url=repo["html_url"],
                description=(repo.get("description") or "").strip(),
                published_at=repo.get("pushed_at") or repo.get("updated_at") or "",
                popularity=int(repo.get("stargazers_count", 0)),
                tags=tags,
            )
        )
    return items


def fetch_show_hn(source: Dict[str, Any], lookback_days: int) -> List[ToolItem]:
    since_ts = int(
        (datetime.now(timezone.utc) - timedelta(days=lookback_days)).timestamp()
    )
    params = urllib.parse.urlencode(
        {
            "tags": "show_hn",
            "numericFilters": f"created_at_i>{since_ts},points>20",
            "hitsPerPage": int(source.get("hits_per_page", 15)),
        }
    )
    url = f"https://hn.algolia.com/api/v1/search?{params}"
    data = _http_get_json(url)

    items: List[ToolItem] = []
    for hit in data.get("hits", []):
        title = (hit.get("title") or "").strip()
        if not title:
            continue
        item_url = hit.get("url") or f"https://news.ycombinator.com/item?id={hit['objectID']}"
        items.append(
            ToolItem(
                source_id=source["id"],
                source_name=source["name"],
                external_id=str(hit["objectID"]),
                title=title.removeprefix("Show HN: ").strip(),
                url=item_url,
                description=(hit.get("story_text") or "Hacker News Show HN 热门开源/效率工具").strip()[:280],
                published_at=hit.get("created_at") or "",
                popularity=int(hit.get("points") or 0),
                tags=["ShowHN", "Efficiency"],
            )
        )
    return items


def fetch_rss(source: Dict[str, Any]) -> List[ToolItem]:
    xml_text = _http_get_text(source["url"])
    root = ET.fromstring(xml_text)
    items: List[ToolItem] = []

    for node in root.findall(".//item")[: int(source.get("limit", 15))]:
        title = (node.findtext("title") or "").strip()
        link = (node.findtext("link") or "").strip()
        desc = (node.findtext("description") or "").strip()
        pub_date = (node.findtext("pubDate") or "").strip()
        if not title or not link:
            continue
        items.append(
            ToolItem(
                source_id=source["id"],
                source_name=source["name"],
                external_id=link,
                title=title,
                url=link,
                description=desc[:280],
                published_at=pub_date,
                popularity=50,
                tags=["RSS"],
            )
        )
    return items


def fetch_all_sources(config: Dict[str, Any]) -> tuple[List[ToolItem], List[str]]:
    """逐个采集启用的数据源；单个源失败不影响整体运行。"""
    lookback_days = int(config.get("lookback_days", 14))
    collected: List[ToolItem] = []
    errors: List[str] = []

    for source in config.get("sources", []):
        if not source.get("enabled", True):
            continue
        source_type = source.get("type")
        try:
            if source_type == "github_search":
                collected.extend(fetch_github_search(source, lookback_days))
            elif source_type == "hackernews_show":
                collected.extend(fetch_show_hn(source, lookback_days))
            elif source_type == "rss":
                collected.extend(fetch_rss(source))
            else:
                errors.append(f"未知数据源类型: {source_type}")
        except Exception as exc:  # noqa: BLE001
            errors.append(f"[{source.get('name', source_type)}] 采集失败: {exc}")

    return collected, errors


def get_demo_items() -> List[ToolItem]:
    """内置离线演示数据，用于零网络验证完整流程。"""
    now = datetime.now(timezone.utc)
    return [
        ToolItem(
            source_id="demo_github",
            source_name="GitHub 实用开源工具",
            external_id="demo-1",
            title="gitleaks/gitleaks",
            url="https://github.com/gitleaks/gitleaks",
            description="Lightweight CLI scanner for detecting hardcoded secrets, API keys, and tokens in git repos before commits.",
            published_at=(now - timedelta(days=1)).isoformat(),
            popularity=18400,
            tags=["security", "cli", "privacy", "Go"],
        ),
        ToolItem(
            source_id="demo_github",
            source_name="GitHub 实用开源工具",
            external_id="demo-2",
            title="usememos/memos",
            url="https://github.com/usememos/memos",
            description="Privacy-first, lightweight self-hosted note-taking and markdown knowledge base with Docker support.",
            published_at=(now - timedelta(days=2)).isoformat(),
            popularity=36200,
            tags=["self-hosted", "markdown", "productivity", "docker"],
        ),
        ToolItem(
            source_id="demo_github",
            source_name="GitHub 实用开源工具",
            external_id="demo-3",
            title="louislam/uptime-kuma",
            url="https://github.com/louislam/uptime-kuma",
            description="Easy-to-use self-hosted monitoring tool with clean status dashboards and webhook alerts for personal servers.",
            published_at=(now - timedelta(days=3)).isoformat(),
            popularity=64500,
            tags=["self-hosted", "monitor", "docker", "automation"],
        ),
        ToolItem(
            source_id="demo_hn",
            source_name="Hacker News Show HN",
            external_id="demo-4",
            title="LocalMask – Offline CSV/PDF PII redaction CLI for finance and IT teams",
            url="https://example.com/localmask",
            description="A local-first command-line tool that masks ID numbers, phone numbers, and account fields without uploading files.",
            published_at=(now - timedelta(days=1)).isoformat(),
            popularity=312,
            tags=["local-first", "privacy", "cli", "security"],
        ),
        ToolItem(
            source_id="demo_hn",
            source_name="Hacker News Show HN",
            external_id="demo-5",
            title="AutoFlowLite – Cron-based RSS and GitHub digest generator with zero-dependency Python",
            url="https://example.com/autoflowlite",
            description="Turn public RSS feeds and APIs into clean weekly newsletters and static pages with minimal LLM token usage.",
            published_at=(now - timedelta(days=4)).isoformat(),
            popularity=185,
            tags=["automation", "workflow", "productivity", "Python"],
        ),
        ToolItem(
            source_id="demo_github",
            source_name="GitHub 实用开源工具",
            external_id="demo-6",
            title="restic/restic",
            url="https://github.com/restic/restic",
            description="Fast, secure, encrypted backup program supporting local disks, SFTP, and object storage.",
            published_at=(now - timedelta(days=5)).isoformat(),
            popularity=27100,
            tags=["backup", "security", "cli", "Go"],
        ),
    ]
