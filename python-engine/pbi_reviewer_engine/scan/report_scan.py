from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

TOKEN_RE = re.compile(
    r"(?:'(?P<tq>[^']+)'\[(?P<cq>[^\]]+)\]|(?P<t>[A-Za-z0-9_ ]+)\[(?P<c>[^\]]+)\]|\[(?P<m>[^\]]+)\])"
)


def _extract_tokens_from_string(raw: str) -> set[str]:
    tokens: set[str] = set()
    for match in TOKEN_RE.finditer(raw):
        if match.group("m"):
            tokens.add(f"[{match.group('m').strip()}]")
            continue

        table_name = (match.group("tq") or match.group("t") or "").strip()
        col_name = (match.group("cq") or match.group("c") or "").strip()
        if table_name and col_name:
            tokens.add(f"{table_name}[{col_name}]")
    return tokens


def _walk(value: Any) -> set[str]:
    tokens: set[str] = set()
    if isinstance(value, dict):
        for nested in value.values():
            tokens.update(_walk(nested))
        return tokens

    if isinstance(value, list):
        for nested in value:
            tokens.update(_walk(nested))
        return tokens

    if isinstance(value, str):
        tokens.update(_extract_tokens_from_string(value))
    return tokens


def scan_report_references(project_path: Path) -> set[str]:
    report_files = list(project_path.rglob("*.Report/**/*.json"))
    if not report_files:
        report_files = [p for p in project_path.rglob("*.json") if ".Report" in str(p)]

    discovered: set[str] = set()
    for json_file in report_files:
        try:
            payload = json.loads(json_file.read_text(encoding="utf-8", errors="ignore"))
        except json.JSONDecodeError:
            continue
        discovered.update(_walk(payload))
    return discovered

