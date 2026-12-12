"""核心管线单元测试（零外部依赖）。"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from src.cli import run_pipeline
from src.fetchers import get_demo_items
from src.models import ToolItem
from src.ranker import filter_items, score_items
from src.storage import RadarStorage
from scripts.pre_push_check import scan_text


class TestToolRadarPipeline(unittest.TestCase):
    def test_filter_noise_and_mega_repos(self) -> None:
        items = [
            ToolItem("s", "S", "1", "awesome-tools", "https://a.example/1", "curated list", "2026-12-01", 5000),
            ToolItem("s", "S", "2", "mega/db", "https://a.example/2", "huge db", "2026-12-01", 90000),
            ToolItem("s", "S", "3", "tiny/toy", "https://a.example/3", "tiny", "2026-12-01", 5),
            ToolItem("s", "S", "4", "good/cli", "https://a.example/4", "local-first cli tool", "2026-12-01", 1200),
        ]
        filters = {
            "min_popularity": 30,
            "max_popularity": 25000,
            "exclude_keywords": ["awesome-", "curated list"],
        }
        kept = filter_items(items, filters)
        self.assertEqual([it.title for it in kept], ["good/cli"])

    def test_score_and_dedup_storage(self) -> None:
        items = get_demo_items()
        scored = score_items(items, {"security": 20, "self-hosted": 15, "cli": 10})
        self.assertGreater(scored[0].score, 0)

        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "test.db"
            storage = RadarStorage(db_path)

            ins1, upd1 = storage.upsert_items(scored)
            self.assertEqual(ins1, len(scored))
            self.assertEqual(upd1, 0)

            ins2, upd2 = storage.upsert_items(scored)
            self.assertEqual(ins2, 0)
            self.assertEqual(upd2, len(scored))
            self.assertEqual(storage.count(), len(scored))

    def test_demo_end_to_end(self) -> None:
        root = Path(__file__).resolve().parent.parent
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            result = run_pipeline(
                config_path=root / "config" / "sources.json",
                db_path=tmp_path / "radar.db",
                output_dir=tmp_path / "output",
                top_n=4,
                demo=True,
                use_llm=False,
            )
            self.assertGreaterEqual(result["top_count"], 1)
            md_file = Path(result["md_path"])
            social_file = Path(result["social_path"])
            html_file = Path(result["html_path"])
            self.assertTrue(md_file.exists())
            self.assertTrue(social_file.exists())
            self.assertTrue(html_file.exists())
            self.assertIn("实用开源与效率工具精选", md_file.read_text(encoding="utf-8"))
            self.assertIn("备选爆款标题", social_file.read_text(encoding="utf-8"))
            self.assertIn("Tool Radar", html_file.read_text(encoding="utf-8"))

    def test_pre_push_secret_scanner(self) -> None:
        fake_token = "ghp_" + "a" * 24
        fake_ip = "192." + "168.10.25"
        sample = (
            f"token = '{fake_token}'\n"
            f"intranet = '{fake_ip}'\n"
            "safe_line = 'hello world'\n"
        )
        findings = scan_text(sample, "demo.py")
        rules = {f["rule"] for f in findings}
        self.assertIn("GitHub Classic Token", rules)
        self.assertIn("Private Intranet IPv4", rules)


if __name__ == "__main__":
    unittest.main()
