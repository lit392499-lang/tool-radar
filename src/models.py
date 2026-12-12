"""数据模型定义。"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


@dataclass
class ToolItem:
    source_id: str
    source_name: str
    external_id: str
    title: str
    url: str
    description: str
    published_at: str
    popularity: int = 0
    tags: List[str] = field(default_factory=list)
    score: float = 0.0
    summary_zh: str = ""
    angle_zh: str = ""
