from __future__ import annotations

import re
from pathlib import Path

from pbi_reviewer_engine.core.contracts import ModelObjectSummary

TABLE_RE = re.compile(r"^\s*table\s+([^\s=]+)", re.IGNORECASE)
MEASURE_RE = re.compile(
    r"^\s*measure\s+(?:'(?P<tq>[^']+)'\[|(?P<t>[^\[]+)\[)(?P<m>[^\]]+)\]",
    re.IGNORECASE,
)
COLUMN_RE = re.compile(
    r"^\s*column\s+(?:'(?P<tq>[^']+)'\[|(?P<t>[^\[]+)\[)(?P<c>[^\]]+)\]",
    re.IGNORECASE,
)
FORMAT_RE = re.compile(r"^\s*formatString\s*:\s*\"([^\"]+)\"", re.IGNORECASE)
DISPLAY_FOLDER_RE = re.compile(
    r"^\s*displayFolder\s*:\s*\"([^\"]+)\"",
    re.IGNORECASE,
)
SORT_BY_RE = re.compile(
    r"^\s*sortByColumn\s*:\s*(?:'(?P<tq>[^']+)'\[|(?P<t>[^\[]+)\[)(?P<c>[^\]]+)\]",
    re.IGNORECASE,
)


def _strip_quotes(name: str) -> str:
    return name.strip().strip("'")


def scan_model_tmdl(project_path: Path) -> ModelObjectSummary:
    summary = ModelObjectSummary()
    model_root = project_path / "definition"
    if not model_root.exists():
        model_root = project_path

    current_measure: str | None = None
    current_table: str | None = None
    current_measure_expr_lines: list[str] = []

    for file_path in model_root.rglob("*.tmdl"):
        current_measure = None
        current_table = None
        current_measure_expr_lines = []
        for line in file_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            if table_match := TABLE_RE.match(line):
                current_table = _strip_quotes(table_match.group(1))
                summary.tables.add(current_table)
                continue

            if measure_match := MEASURE_RE.match(line):
                table_name = _strip_quotes(measure_match.group("tq") or measure_match.group("t"))
                measure_name = measure_match.group("m").strip()
                measure_fq = f"{table_name}[{measure_name}]"
                summary.measures.add(measure_fq)
                summary.tables.add(table_name)
                current_measure = measure_fq
                current_measure_expr_lines = []
                continue

            if column_match := COLUMN_RE.match(line):
                table_name = _strip_quotes(column_match.group("tq") or column_match.group("t"))
                column_name = column_match.group("c").strip()
                column_fq = f"{table_name}[{column_name}]"
                summary.columns.add(column_fq)
                summary.tables.add(table_name)
                current_measure = None
                continue

            if sort_match := SORT_BY_RE.match(line):
                table_name = _strip_quotes(sort_match.group("tq") or sort_match.group("t"))
                column_name = sort_match.group("c").strip()
                summary.sort_by_columns.add(f"{table_name}[{column_name}]")
                continue

            if current_measure:
                stripped = line.strip()
                if stripped and not stripped.startswith("//"):
                    current_measure_expr_lines.append(line)
                    summary.measure_expressions[current_measure] = "\n".join(current_measure_expr_lines).strip()

                if format_match := FORMAT_RE.match(line):
                    summary.measure_format_strings[current_measure] = format_match.group(1).strip()
                if display_folder_match := DISPLAY_FOLDER_RE.match(line):
                    summary.measure_display_folders[current_measure] = display_folder_match.group(1).strip()

    for rel_file in model_root.rglob("*relationships*.json"):
        rel_text = rel_file.read_text(encoding="utf-8", errors="ignore")
        for token in re.findall(r"'?([A-Za-z0-9_ ]+)'?\[([^\]]+)\]", rel_text):
            summary.relationship_columns.add(f"{token[0].strip()}[{token[1].strip()}]")

    return summary

