"""简报摘要生成模块：默认 0-Token 规则摘要，可选低 Token 单次批量 LLM 精编。"""

from __future__ import annotations

import json
import os
import urllib.request
from typing import List

from .models import ToolItem


def _rule_based_enrich(item: ToolItem) -> None:
    tags_lower = {t.lower() for t in item.tags}
    highlights: List[str] = []
    if "self-hosted" in tags_lower or "docker" in tags_lower:
        highlights.append("支持自托管/容器化部署，数据掌握在自己手里")
    if "security" in tags_lower or "privacy" in tags_lower or "local-first" in tags_lower:
        highlights.append("强调隐私与本地安全，适合对数据合规敏感的个人或团队")
    if "automation" in tags_lower or "workflow" in tags_lower:
        highlights.append("主打流程自动化，能直接替代高频重复操作")
    if "cli" in tags_lower or "terminal" in tags_lower:
        highlights.append("命令行轻量运行，便于集成到脚本或定时任务")
    if not highlights:
        highlights.append("近期社区关注度较高的实用开源效率项目")

    desc = item.description or "暂无官方简介，建议打开原链接查看 README。"
    item.summary_zh = f"{desc}（亮点：{'；'.join(highlights[:2])}）"

    if "security" in tags_lower or "privacy" in tags_lower:
        item.angle_zh = "自媒体选题角度：聚焦“数据不出本地 / 零门槛安全防护”，对比传统云端工具的隐私风险。"
    elif "self-hosted" in tags_lower:
        item.angle_zh = "自媒体选题角度：主打“5 分钟 Docker 自建替代付费 SaaS”，突出省钱与可控。"
    else:
        item.angle_zh = "自媒体选题角度：用“1 个真实痛点 + 3 步上手演示”做成短图文或实测视频。"


def _llm_batch_enrich(items: List[ToolItem]) -> tuple[bool, str]:
    """将 Top N 条目合并为单次请求调用兼容 OpenAI 接口的 LLM，最大化省 Token。"""
    api_key = os.getenv("LLM_API_KEY", "").strip()
    if not api_key:
        return False, "未检测到环境变量 LLM_API_KEY，已自动回退为 0-Token 规则模式。"

    base_url = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.getenv("LLM_MODEL", "gpt-4o-mini").strip()

    payload_items = [
        {
            "index": idx,
            "title": it.title,
            "description": it.description[:240],
            "tags": it.tags[:5],
            "popularity": it.popularity,
        }
        for idx, it in enumerate(items)
    ]

    prompt = (
        "你是一位关注实用开源与效率工具的科技编辑。"
        "请为下面 JSON 数组中的每个工具生成极简中文点评，"
        "严格返回 JSON 对象 {\"items\": [{\"index\": 0, \"summary_zh\": \"一句话看懂它解决什么痛点（<=70字）\", "
        "\"angle_zh\": \"适合小红书/公众号的切入角度（<=45字）\"}]}，不要输出多余解释。\n"
        + json.dumps(payload_items, ensure_ascii=False)
    )

    body = json.dumps(
        {
            "model": model,
            "temperature": 0.3,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": "只输出合法 JSON。"},
                {"role": "user", "content": prompt},
            ],
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        f"{base_url}/chat/completions",
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
    )

    try:
        with urllib.request.urlopen(req, timeout=40) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
        content = raw["choices"][0]["message"]["content"]
        parsed = json.loads(content)
        for entry in parsed.get("items", []):
            idx = int(entry["index"])
            if 0 <= idx < len(items):
                items[idx].summary_zh = str(entry.get("summary_zh", "")).strip()
                items[idx].angle_zh = str(entry.get("angle_zh", "")).strip()
        return True, f"已使用模型 {model} 单次批量精编 {len(items)} 条内容。"
    except Exception as exc:  # noqa: BLE001
        return False, f"LLM 调用失败（{exc}），已自动回退为 0-Token 规则模式。"


def enrich_items(items: List[ToolItem], use_llm: bool = False) -> str:
    if not items:
        return "没有待处理的条目。"

    if use_llm:
        ok, msg = _llm_batch_enrich(items)
        if ok:
            # 补齐可能缺失的条目
            for it in items:
                if not it.summary_zh:
                    _rule_based_enrich(it)
            return msg

        for it in items:
            _rule_based_enrich(it)
        return msg

    for it in items:
        _rule_based_enrich(it)
    return f"已使用 0-Token 规则模式处理 {len(items)} 条内容。"
