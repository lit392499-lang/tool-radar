"""命令行入口：串联 采集 -> 规则打分 -> SQLite去重 -> 摘要 -> Markdown/HTML 输出。"""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict

from .fetchers import fetch_all_sources, get_demo_items
from .ranker import score_items
from .renderer import render_html, render_markdown, render_social_draft
from .storage import RadarStorage
from .summarizer import enrich_items

ROOT_DIR = Path(__file__).resolve().parent.parent


def load_config(config_path: Path) -> Dict[str, Any]:
    return json.loads(config_path.read_text(encoding="utf-8"))


def run_pipeline(
    config_path: Path,
    db_path: Path,
    output_dir: Path,
    top_n: int | None = None,
    demo: bool = False,
    use_llm: bool = False,
    render_only: bool = False,
) -> Dict[str, Any]:
    config = load_config(config_path)
    limit = top_n or int(config.get("top_n", 8))
    storage = RadarStorage(db_path)

    errors = []
    inserted = 0
    updated = 0

    if not render_only:
        if demo:
            raw_items = get_demo_items()
        else:
            raw_items, errors = fetch_all_sources(config)

        scored = score_items(
            raw_items,
            config.get("keywords_boost", {}),
            filters=config.get("filters"),
        )
        inserted, updated = storage.upsert_items(scored)

    top_items = storage.get_top_items(limit=limit)
    summary_msg = enrich_items(top_items, use_llm=use_llm)

    if top_items:
        storage.upsert_items(top_items)

    date_str = datetime.now().strftime("%Y-%m-%d")
    md_path = render_markdown(
        top_items, output_dir / "digests" / f"{date_str}.md", date_str
    )
    social_path = render_social_draft(
        top_items, output_dir / "digests" / f"{date_str}-social.md", date_str
    )
    html_path = render_html(
        top_items, output_dir / "site" / "index.html", date_str, storage.count()
    )

    return {
        "inserted": inserted,
        "updated": updated,
        "total_stored": storage.count(),
        "top_count": len(top_items),
        "summary_msg": summary_msg,
        "errors": errors,
        "md_path": str(md_path),
        "social_path": str(social_path),
        "html_path": str(html_path),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Tool Radar - 实用开源与效率工具自动化简报管道"
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=ROOT_DIR / "config" / "sources.json",
        help="数据源配置文件路径",
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=ROOT_DIR / "data" / "radar.db",
        help="SQLite 数据库路径",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT_DIR / "output",
        help="输出目录",
    )
    parser.add_argument("--top", type=int, default=None, help="本期精选条数")
    parser.add_argument(
        "--demo",
        action="store_true",
        help="使用内置离线演示数据跑通完整流程（不发网络请求）",
    )
    parser.add_argument(
        "--use-llm",
        action="store_true",
        help="启用单次批量 LLM 精编（需设置环境变量 LLM_API_KEY）",
    )
    parser.add_argument(
        "--render-only",
        action="store_true",
        help="不重新采集，直接从 SQLite 重新渲染 Markdown 和 HTML",
    )
    args = parser.parse_args()

    result = run_pipeline(
        config_path=args.config,
        db_path=args.db,
        output_dir=args.output,
        top_n=args.top,
        demo=args.demo,
        use_llm=args.use_llm,
        render_only=args.render_only,
    )

    print("=== Tool Radar 运行完成 ===")
    print(f"新增入库: {result['inserted']} | 更新: {result['updated']} | 库内总计: {result['total_stored']}")
    print(f"摘要状态: {result['summary_msg']}")
    if result["errors"]:
        print("部分数据源告警:")
        for err in result["errors"]:
            print(f"  - {err}")
    print(f"Markdown 简报: {result['md_path']}")
    print(f"自媒体草稿: {result['social_path']}")
    print(f"静态网页预览: {result['html_path']}")


if __name__ == "__main__":
    main()
