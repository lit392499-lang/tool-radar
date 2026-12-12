"""本地上传前敏感信息与权限防泄露扫描器（0 依赖，纯本地运行）。"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple

ROOT_DIR = Path(__file__).resolve().parent.parent

SKIP_DIRS = {".git", "__pycache__", ".venv", "venv", "output", "data"}
FORBIDDEN_FILE_NAMES = {".env", ".env.local", ".env.production", "id_rsa", "id_ed25519"}
FORBIDDEN_SUFFIXES = {".pem", ".key", ".p12", ".pfx", ".db", ".sqlite", ".sqlite3"}

SECRET_PATTERNS: List[Tuple[str, re.Pattern[str]]] = [
    ("GitHub Classic Token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b")),
    ("GitHub Fine-Grained Token", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b")),
    ("OpenAI/LLM Secret Key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("Google API Key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("Private Key Header", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    (
        "Hardcoded Secret Assignment",
        re.compile(
            r"(?i)\b(?:api_key|secret_key|access_token|password|passwd|github_token)\s*[:=]\s*['\"][^'\"$\{]{8,}['\"]"
        ),
    ),
    (
        "Private Intranet IPv4",
        re.compile(
            r"\b(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[0-1])\.\d{1,3}\.\d{1,3})\b"
        ),
    ),
    ("CN Mobile Number", re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")),
    (
        "CN ID Card Number",
        re.compile(r"(?<!\d)[1-9]\d{5}(?:19|20)\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])\d{3}[0-9Xx](?!\d)"),
    ),
]


def scan_text(text: str, rel_path: str) -> List[Dict[str, str]]:
    findings: List[Dict[str, str]] = []
    for line_no, line in enumerate(text.splitlines(), start=1):
        for rule_name, pattern in SECRET_PATTERNS:
            if pattern.search(line):
                findings.append(
                    {
                        "file": rel_path,
                        "line": str(line_no),
                        "rule": rule_name,
                    }
                )
    return findings


def scan_directory(target_dir: Path) -> List[Dict[str, str]]:
    findings: List[Dict[str, str]] = []
    for path in sorted(target_dir.rglob("*")):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if not path.is_file():
            continue

        rel_path = str(path.relative_to(target_dir))
        if path.name in FORBIDDEN_FILE_NAMES or path.suffix.lower() in FORBIDDEN_SUFFIXES:
            findings.append(
                {
                    "file": rel_path,
                    "line": "0",
                    "rule": "Forbidden Sensitive File Type",
                }
            )
            continue

        # 跳过脚本自身正则示例定义以外的二进制文件
        if rel_path.replace("\\", "/") == "scripts/pre_push_check.py":
            continue

        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue

        findings.extend(scan_text(content, rel_path))

    return findings


def main() -> int:
    target = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT_DIR
    findings = scan_directory(target)
    if findings:
        print(f"[BLOCKED] 扫描到 {len(findings)} 处疑似敏感信息/高危文件，已阻止上传：")
        for item in findings:
            print(f"  - {item['file']}:{item['line']}  [{item['rule']}]")
        return 1

    print(f"[PASS] 上传前安全筛查通过：{target} 未发现密钥、内网 IP 或敏感文件。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
