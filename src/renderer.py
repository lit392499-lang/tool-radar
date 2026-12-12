"""Markdown 简报与静态网页渲染模块（0 Token）。"""

from __future__ import annotations

import html
from datetime import datetime
from pathlib import Path
from typing import List

from .models import ToolItem


def render_markdown(items: List[ToolItem], output_path: Path, date_str: str) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    lines: List[str] = [
        f"# 实用开源与效率工具精选 · {date_str}",
        "",
        f"> 本期共筛选 **{len(items)}** 个高价值项目（由 Tool Radar 自动采集、去重、规则打分生成）。",
        "",
    ]

    for idx, item in enumerate(items, start=1):
        tags_text = " ".join(f"`{t}`" for t in item.tags) if item.tags else "`Tool`"
        lines.extend(
            [
                f"## {idx}. [{item.title}]({item.url})",
                f"- **来源**：{item.source_name} | **热度**：{item.popularity} | **综合分**：{item.score}",
                f"- **标签**：{tags_text}",
                f"- **核心亮点**：{item.summary_zh or item.description}",
                f"- **内容切入点**：{item.angle_zh or '适合结合真实使用场景做简短实测展示。'}",
                "",
            ]
        )

    output_path.write_text("\n".join(lines), encoding="utf-8")
    return output_path


def render_social_draft(
    items: List[ToolItem], output_path: Path, date_str: str
) -> Path:
    """生成可直接微调发布的小红书/公众号图文草稿（0 Token）。"""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    picks = items[:3]
    names = "、".join(it.title.split("/")[-1] for it in picks)

    lines: List[str] = [
        f"# 自媒体发布草稿 · {date_str}",
        "",
        "## 备选爆款标题（3 选 1）",
        f"1. 别再花冤枉钱买订阅了！这 {len(picks)} 个开源免费效率工具真香（{names}）",
        f"2. GitHub 本周私藏：我用脚本筛出 {len(picks)} 个小而美神器，第 1 个就省下大把时间",
        f"3. 程序员/效率党自用清单：数据可控、免费开源的 {len(picks)} 款宝藏工具",
        "",
        "## 开场钩子（直接放正文前两行）",
        f"每天在 GitHub 翻工具太费时间，我写了个自动化脚本，专门过滤掉烂大街的大项目，只筛最近活跃、实用且免费的开源小工具。本期挑出最值得立刻上手的 {len(picks)} 个：",
        "",
        "## 正文卡片",
        "",
    ]

    for idx, item in enumerate(picks, start=1):
        short_name = item.title.split("/")[-1]
        lines.extend(
            [
                f"### {idx}. {short_name}（★ {item.popularity}）",
                f"- **一句话看懂**：{item.summary_zh or item.description}",
                f"- **为什么推荐**：{item.angle_zh or '免费开源、上手成本低，适合个人效率提升。'}",
                f"- **开源地址**：{item.url}",
                "",
            ]
        )

    lines.extend(
        [
            "## 结尾互动（提升评论与收藏）",
            "你平时最想用开源工具替代哪款付费软件？评论区留言，下期我直接帮你筛出来并做实测！",
            "",
            "## 推荐标签",
            "#开源工具 #效率神器 #GitHub宝藏项目 #自托管 #独立开发 #打工人的效率工具",
            "",
        ]
    )

    output_path.write_text("\n".join(lines), encoding="utf-8")
    return output_path


def render_html(
    items: List[ToolItem],
    output_path: Path,
    date_str: str,
    total_stored: int,
) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    all_tags = sorted({tag for item in items for tag in item.tags})
    tag_buttons = "\n".join(
        f'<button class="tag-btn" data-tag="{html.escape(t.lower())}">{html.escape(t)}</button>'
        for t in all_tags
    )

    cards_html: List[str] = []
    for idx, item in enumerate(items, start=1):
        tags_attr = " ".join(html.escape(t.lower()) for t in item.tags)
        tags_badges = "".join(
            f'<span class="badge">{html.escape(t)}</span>' for t in item.tags
        )
        cards_html.append(
            f"""
            <article class="card" data-tags="{tags_attr}">
              <div class="card-top">
                <span class="rank">#{idx}</span>
                <span class="source">{html.escape(item.source_name)}</span>
                <span class="metric">★ {item.popularity} · Score {item.score}</span>
              </div>
              <h2><a href="{html.escape(item.url)}" target="_blank" rel="noopener noreferrer">{html.escape(item.title)}</a></h2>
              <p class="summary">{html.escape(item.summary_zh or item.description)}</p>
              <p class="angle">{html.escape(item.angle_zh)}</p>
              <div class="tags">{tags_badges}</div>
            </article>
            """
        )

    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M")
    page = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Tool Radar · 实用开源与效率工具精选 ({date_str})</title>
  <style>
    :root {{
      --bg: #0f172a;
      --surface: #1e293b;
      --surface-hover: #273549;
      --text: #f1f5f9;
      --muted: #94a3b8;
      --accent: #38bdf8;
      --accent-soft: rgba(56, 189, 248, 0.14);
      --border: rgba(148, 163, 184, 0.18);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
      background: radial-gradient(circle at top, #172554 0%, var(--bg) 52%);
      color: var(--text);
      line-height: 1.6;
      min-height: 100vh;
    }}
    .container {{
      max-width: 1040px;
      margin: 0 auto;
      padding: 36px 20px 64px;
    }}
    header {{
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: flex-end;
      gap: 16px;
      margin-bottom: 24px;
      border-bottom: 1px solid var(--border);
      padding-bottom: 20px;
    }}
    h1 {{
      margin: 0 0 6px;
      font-size: 28px;
      letter-spacing: -0.02em;
    }}
    .subtitle {{
      margin: 0;
      color: var(--muted);
      font-size: 14px;
    }}
    .stats {{
      display: flex;
      gap: 12px;
      flex-wrap: wrap;
    }}
    .stat-pill {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 999px;
      padding: 6px 14px;
      font-size: 13px;
      color: var(--muted);
    }}
    .stat-pill strong {{ color: var(--accent); }}
    .toolbar {{
      display: flex;
      flex-direction: column;
      gap: 12px;
      margin-bottom: 24px;
    }}
    #searchInput {{
      width: 100%;
      padding: 12px 16px;
      border-radius: 12px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      font-size: 15px;
      outline: none;
    }}
    #searchInput:focus {{ border-color: var(--accent); }}
    .tag-bar {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }}
    .tag-btn {{
      background: var(--surface);
      color: var(--muted);
      border: 1px solid var(--border);
      border-radius: 999px;
      padding: 5px 12px;
      font-size: 12px;
      cursor: pointer;
      transition: all 0.15s ease;
    }}
    .tag-btn:hover, .tag-btn.active {{
      background: var(--accent-soft);
      color: var(--accent);
      border-color: var(--accent);
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(310px, 1fr));
      gap: 16px;
    }}
    .card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: 20px;
      display: flex;
      flex-direction: column;
      gap: 10px;
      transition: transform 0.15s ease, background 0.15s ease;
    }}
    .card:hover {{
      transform: translateY(-2px);
      background: var(--surface-hover);
    }}
    .card-top {{
      display: flex;
      align-items: center;
      gap: 8px;
      font-size: 12px;
      color: var(--muted);
    }}
    .rank {{
      color: var(--accent);
      font-weight: 700;
    }}
    .metric {{ margin-left: auto; }}
    .card h2 {{
      margin: 0;
      font-size: 18px;
      line-height: 1.35;
    }}
    .card h2 a {{
      color: var(--text);
      text-decoration: none;
    }}
    .card h2 a:hover {{ color: var(--accent); }}
    .summary {{
      margin: 0;
      font-size: 14px;
      color: #cbd5e1;
    }}
    .angle {{
      margin: 0;
      font-size: 13px;
      color: #7dd3fc;
      background: var(--accent-soft);
      padding: 8px 10px;
      border-radius: 8px;
    }}
    .tags {{
      margin-top: auto;
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      padding-top: 4px;
    }}
    .badge {{
      font-size: 11px;
      padding: 2px 8px;
      border-radius: 6px;
      background: rgba(148, 163, 184, 0.14);
      color: var(--muted);
    }}
    footer {{
      margin-top: 40px;
      text-align: center;
      color: var(--muted);
      font-size: 12px;
    }}
    .hidden {{ display: none !important; }}
  </style>
</head>
<body>
  <div class="container">
    <header>
      <div>
        <h1>Tool Radar · 开源效率工具精选</h1>
        <p class="subtitle">自动化采集 · SQLite 去重 · 规则初筛 · 低 Token 简报管道</p>
      </div>
      <div class="stats">
        <span class="stat-pill">本期精选 <strong>{len(items)}</strong></span>
        <span class="stat-pill">累计入库 <strong>{total_stored}</strong></span>
        <span class="stat-pill">更新于 <strong>{generated_at}</strong></span>
      </div>
    </header>

    <section class="toolbar">
      <input id="searchInput" type="search" placeholder="搜索工具名称、简介或标签..." />
      <div class="tag-bar">
        <button class="tag-btn active" data-tag="all">全部</button>
        {tag_buttons}
      </div>
    </section>

    <main class="grid" id="cardGrid">
      {''.join(cards_html)}
    </main>

    <footer>
      Generated by Tool Radar · 可直接部署至 GitHub Pages / Cloudflare Pages
    </footer>
  </div>

  <script>
    const searchInput = document.getElementById('searchInput');
    const tagButtons = document.querySelectorAll('.tag-btn');
    const cards = document.querySelectorAll('.card');
    let activeTag = 'all';

    function applyFilter() {{
      const q = searchInput.value.trim().toLowerCase();
      cards.forEach(card => {{
        const text = card.innerText.toLowerCase();
        const tags = (card.dataset.tags || '').split(' ');
        const matchTag = activeTag === 'all' || tags.includes(activeTag);
        const matchQuery = !q || text.includes(q);
        card.classList.toggle('hidden', !(matchTag && matchQuery));
      }});
    }}

    searchInput.addEventListener('input', applyFilter);
    tagButtons.forEach(btn => {{
      btn.addEventListener('click', () => {{
        tagButtons.forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        activeTag = btn.dataset.tag;
        applyFilter();
      }});
    }});
  </script>
</body>
</html>
"""
    output_path.write_text(page, encoding="utf-8")
    return output_path
