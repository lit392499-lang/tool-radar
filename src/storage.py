"""SQLite 持久化与去重模块（0 Token）。"""

from __future__ import annotations

from contextlib import contextmanager
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Iterator, List

from .models import ToolItem


class RadarStorage:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source_id TEXT NOT NULL,
                    source_name TEXT NOT NULL,
                    external_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    url TEXT NOT NULL UNIQUE,
                    description TEXT NOT NULL DEFAULT '',
                    published_at TEXT NOT NULL,
                    popularity INTEGER NOT NULL DEFAULT 0,
                    tags_json TEXT NOT NULL DEFAULT '[]',
                    score REAL NOT NULL DEFAULT 0,
                    summary_zh TEXT NOT NULL DEFAULT '',
                    angle_zh TEXT NOT NULL DEFAULT '',
                    first_seen_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_items_score ON items (score DESC)"
            )

    def upsert_items(self, items: Iterable[ToolItem]) -> tuple[int, int]:
        """按 URL 去重入库，返回 (新增条数, 更新条数)。"""
        now = datetime.now(timezone.utc).isoformat()
        inserted = 0
        updated = 0

        with self._connect() as conn:
            for item in items:
                existing = conn.execute(
                    "SELECT id, summary_zh, angle_zh FROM items WHERE url = ?",
                    (item.url,),
                ).fetchone()

                tags_json = json.dumps(item.tags, ensure_ascii=False)
                if existing is None:
                    conn.execute(
                        """
                        INSERT INTO items (
                            source_id, source_name, external_id, title, url,
                            description, published_at, popularity, tags_json,
                            score, summary_zh, angle_zh, first_seen_at, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            item.source_id,
                            item.source_name,
                            item.external_id,
                            item.title,
                            item.url,
                            item.description,
                            item.published_at,
                            item.popularity,
                            tags_json,
                            item.score,
                            item.summary_zh,
                            item.angle_zh,
                            now,
                            now,
                        ),
                    )
                    inserted += 1
                else:
                    summary_zh = item.summary_zh or existing["summary_zh"]
                    angle_zh = item.angle_zh or existing["angle_zh"]
                    conn.execute(
                        """
                        UPDATE items
                        SET title = ?, description = ?, popularity = ?,
                            tags_json = ?, score = ?, summary_zh = ?,
                            angle_zh = ?, updated_at = ?
                        WHERE id = ?
                        """,
                        (
                            item.title,
                            item.description,
                            item.popularity,
                            tags_json,
                            item.score,
                            summary_zh,
                            angle_zh,
                            now,
                            existing["id"],
                        ),
                    )
                    updated += 1

        return inserted, updated

    def get_top_items(self, limit: int = 8) -> List[ToolItem]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM items
                ORDER BY score DESC, popularity DESC, updated_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

        result: List[ToolItem] = []
        for row in rows:
            result.append(
                ToolItem(
                    source_id=row["source_id"],
                    source_name=row["source_name"],
                    external_id=row["external_id"],
                    title=row["title"],
                    url=row["url"],
                    description=row["description"],
                    published_at=row["published_at"],
                    popularity=int(row["popularity"]),
                    tags=json.loads(row["tags_json"] or "[]"),
                    score=float(row["score"]),
                    summary_zh=row["summary_zh"],
                    angle_zh=row["angle_zh"],
                )
            )
        return result

    def count(self) -> int:
        with self._connect() as conn:
            row = conn.execute("SELECT COUNT(*) AS cnt FROM items").fetchone()
            return int(row["cnt"])
