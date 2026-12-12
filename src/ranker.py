"""规则过滤与打分模块（纯 Python，0 Token）。"""

from __future__ import annotations

import math
from typing import Any, Dict, List

from .models import ToolItem


def filter_items(
    items: List[ToolItem], filters: Dict[str, Any] | None = None
) -> List[ToolItem]:
    """过滤掉巨无霸基础设施、过冷门项目或纯列表类噪音，保留“小而美高潜工具”。"""
    if not filters:
        return list(items)

    min_pop = int(filters.get("min_popularity", 0))
    max_pop = int(filters.get("max_popularity", 0))
    exclude_keywords = [
        kw.lower() for kw in filters.get("exclude_keywords", []) if kw
    ]

    kept: List[ToolItem] = []
    for item in items:
        if min_pop and item.popularity < min_pop:
            continue
        if max_pop and item.popularity > max_pop:
            continue

        haystack = f"{item.title} {item.description}".lower()
        if any(kw in haystack for kw in exclude_keywords):
            continue

        kept.append(item)
    return kept


def score_items(
    items: List[ToolItem],
    keywords_boost: Dict[str, int],
    filters: Dict[str, Any] | None = None,
) -> List[ToolItem]:
    """先去噪，再按热度对数分 + 新秀甜点区加权 + 实用关键词加权计算综合分。"""
    candidates = filter_items(items, filters)

    for item in candidates:
        popularity_score = math.log10(max(item.popularity, 1) + 1) * 15.0
        # 甜点区加分：100 ~ 8000 热度通常是“已经过验证、但还没烂大街”的高潜好工具
        sweet_spot_bonus = 8.0 if 100 <= item.popularity <= 8000 else 0.0

        haystack = " ".join(
            [item.title, item.description, " ".join(item.tags)]
        ).lower()

        keyword_score = 0.0
        matched_tags = list(item.tags)
        for keyword, weight in keywords_boost.items():
            if keyword.lower() in haystack:
                keyword_score += float(weight)
                if keyword.lower() not in [t.lower() for t in matched_tags]:
                    matched_tags.append(keyword)

        item.tags = matched_tags[:6]
        item.score = round(popularity_score + sweet_spot_bonus + keyword_score, 2)

    return sorted(candidates, key=lambda x: (x.score, x.popularity), reverse=True)
