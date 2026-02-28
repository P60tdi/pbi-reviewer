from __future__ import annotations

import json
import re
from pathlib import Path

from pbi_reviewer_engine.core.model import CalcGroupDefinition, Hierarchy, ModelObjectSummary, Relationship, RoleDefinition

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
DISPLAY_FOLDER_RE = re.compile(r"^\s*displayFolder\s*:\s*\"([^\"]+)\"", re.IGNORECASE)
SORT_BY_RE = re.compile(
    r"^\s*sortByColumn\s*:\s*(?:'(?P<tq>[^']+)'\[|(?P<t>[^\[]+)\[)(?P<c>[^\]]+)\]",
    re.IGNORECASE,
)
HIERARCHY_RE = re.compile(r"^\s*hierarchy\s+([^\s=]+)", re.IGNORECASE)
LEVEL_RE = re.compile(r"^\s*level\s+(?:'(?P<tq>[^']+)'\[|(?P<t>[^\[]+)\[)(?P<c>[^\]]+)\]", re.IGNORECASE)


def _strip_quotes(name: str) -> str:
    return name.strip().strip("'")


def scan_semantic_model(project_path: Path) -> ModelObjectSummary:
    summary = ModelObjectSummary()
    model_root = _find_model_root(project_path)

    for file_path in model_root.rglob("*.tmdl"):
        _scan_tmdl_file(file_path, summary)

    _scan_model_json_fragments(model_root, summary)
    return summary


def _find_model_root(project_path: Path) -> Path:
    semantic_dirs = [p for p in project_path.rglob("*.SemanticModel") if p.is_dir()]
    if semantic_dirs:
        for candidate in semantic_dirs:
            definition = candidate / "definition"
            if definition.exists():
                return definition
        return semantic_dirs[0]

    definition = project_path / "definition"
    return definition if definition.exists() else project_path


def _scan_tmdl_file(file_path: Path, summary: ModelObjectSummary) -> None:
    current_measure: str | None = None
    current_table: str | None = None
    current_hierarchy: Hierarchy | None = None
    current_measure_expr_lines: list[str] = []

    for line in file_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        if table_match := TABLE_RE.match(line):
            current_table = _strip_quotes(table_match.group(1))
            summary.tables.add(current_table)
            current_hierarchy = None
            continue

        if measure_match := MEASURE_RE.match(line):
            table_name = _strip_quotes(measure_match.group("tq") or measure_match.group("t"))
            measure_name = measure_match.group("m").strip()
            measure_fq = f"{table_name}[{measure_name}]"
            summary.measures.add(measure_fq)
            summary.tables.add(table_name)
            current_measure = measure_fq
            current_measure_expr_lines = []
            current_hierarchy = None
            continue

        if column_match := COLUMN_RE.match(line):
            table_name = _strip_quotes(column_match.group("tq") or column_match.group("t"))
            column_name = column_match.group("c").strip()
            summary.columns.add(f"{table_name}[{column_name}]")
            summary.tables.add(table_name)
            current_measure = None
            current_hierarchy = None
            continue

        if sort_match := SORT_BY_RE.match(line):
            table_name = _strip_quotes(sort_match.group("tq") or sort_match.group("t"))
            column_name = sort_match.group("c").strip()
            summary.sort_by_columns.add(f"{table_name}[{column_name}]")
            continue

        if hierarchy_match := HIERARCHY_RE.match(line):
            if not current_table:
                continue
            current_hierarchy = Hierarchy(table=current_table, name=_strip_quotes(hierarchy_match.group(1)))
            summary.hierarchies.append(current_hierarchy)
            current_measure = None
            continue

        if current_hierarchy and (level_match := LEVEL_RE.match(line)):
            level_table = _strip_quotes(level_match.group("tq") or level_match.group("t"))
            level_col = level_match.group("c").strip()
            current_hierarchy.levels.append(f"{level_table}[{level_col}]")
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


def _scan_model_json_fragments(model_root: Path, summary: ModelObjectSummary) -> None:
    for json_file in model_root.rglob("*.json"):
        content = json_file.read_text(encoding="utf-8", errors="ignore")
        try:
            payload = json.loads(content)
        except json.JSONDecodeError:
            continue

        for relationship in _extract_relationships(payload):
            summary.relationships.append(relationship)
            summary.relationship_columns.add(relationship.from_column)
            summary.relationship_columns.add(relationship.to_column)

        for role in _extract_roles(payload):
            summary.roles.append(role)

        for calc_group in _extract_calc_groups(payload):
            summary.calculation_groups.append(calc_group)


def _extract_relationships(payload: object) -> list[Relationship]:
    relationships: list[Relationship] = []
    if isinstance(payload, dict):
        if {"fromTable", "fromColumn", "toTable", "toColumn"}.issubset(payload.keys()):
            relationships.append(
                Relationship(
                    from_column=f"{payload['fromTable']}[{payload['fromColumn']}]",
                    to_column=f"{payload['toTable']}[{payload['toColumn']}]",
                )
            )
        for value in payload.values():
            relationships.extend(_extract_relationships(value))
    elif isinstance(payload, list):
        for value in payload:
            relationships.extend(_extract_relationships(value))
    return relationships


def _extract_roles(payload: object) -> list[RoleDefinition]:
    roles: list[RoleDefinition] = []
    if isinstance(payload, dict):
        name = payload.get("name")
        table_permissions = payload.get("tablePermissions")
        if isinstance(name, str) and isinstance(table_permissions, list):
            expressions = [str(tp.get("filterExpression", "")) for tp in table_permissions if isinstance(tp, dict)]
            roles.append(RoleDefinition(name=name, expressions=[e for e in expressions if e]))
        for value in payload.values():
            roles.extend(_extract_roles(value))
    elif isinstance(payload, list):
        for value in payload:
            roles.extend(_extract_roles(value))
    return roles


def _extract_calc_groups(payload: object) -> list[CalcGroupDefinition]:
    groups: list[CalcGroupDefinition] = []
    if isinstance(payload, dict):
        if payload.get("calculationGroup") is True and isinstance(payload.get("name"), str):
            items = payload.get("calculationItems", [])
            item_names = [str(item.get("name")) for item in items if isinstance(item, dict) and item.get("name")]
            groups.append(CalcGroupDefinition(table=str(payload["name"]), items=item_names))
        for value in payload.values():
            groups.extend(_extract_calc_groups(value))
    elif isinstance(payload, list):
        for value in payload:
            groups.extend(_extract_calc_groups(value))
    return groups

