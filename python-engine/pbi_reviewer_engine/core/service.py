from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from pbi_reviewer_engine.core.actions import Action
from pbi_reviewer_engine.core.contracts import ScanFindings, ScanResponse
from pbi_reviewer_engine.gen.te2_script import generate_te2_script
from pbi_reviewer_engine.patch.report_patch import create_patched_project_copy
from pbi_reviewer_engine.rules.recommendations import filter_actions, generate_recommendations
from pbi_reviewer_engine.scan.dax_dependencies import extract_dax_dependencies, resolve_transitive_measure_usage
from pbi_reviewer_engine.scan.report_scan import scan_report_references
from pbi_reviewer_engine.scan.semantic_scan import scan_semantic_model


@dataclass
class SessionState:
    session_id: str
    project_path: Path
    scan_response: ScanResponse


_SESSION: SessionState | None = None


def detect_pbip_projects(workspace_path: str) -> list[str]:
    root = Path(workspace_path).resolve()
    detected: set[Path] = set()
    for pbip in root.rglob("*.pbip"):
        detected.add(pbip.parent)
    for semantic_model in root.rglob("*.SemanticModel"):
        detected.add(semantic_model.parent)
    return sorted(str(p) for p in detected)


def run_scan(project_path: str, ai_enabled: bool = False) -> SessionState:
    root = Path(project_path).resolve()
    model = scan_semantic_model(root)
    report_tokens = scan_report_references(root)

    report_used_measures = {token for token in report_tokens if token.startswith("[")}
    report_used_columns = {token for token in report_tokens if token and not token.startswith("[")}

    role_tokens = _tokens_from_roles(model.roles)
    role_measures = {token for token in role_tokens if token.startswith("[")}
    role_columns = {token for token in role_tokens if token and not token.startswith("[")}

    seed_measures = report_used_measures | role_measures
    transitive_measures = resolve_transitive_measure_usage(seed_measures, model.measure_expressions)
    transitive_columns = set(report_used_columns | role_columns)

    for measure in transitive_measures:
        expression = model.measure_expressions.get(measure, "")
        _, cols = extract_dax_dependencies(expression)
        transitive_columns.update(cols)

    findings = ScanFindings(
        used_measures=transitive_measures,
        used_columns=transitive_columns,
        unused_measures={m for m in model.measures if m not in transitive_measures},
        unused_columns={c for c in model.columns if c not in transitive_columns},
    )
    recommendations = generate_recommendations(model, findings, ai_enabled=ai_enabled)
    response = ScanResponse(
        project_path=str(root),
        model=model,
        findings=findings,
        recommendations=recommendations,
    )
    state = SessionState(session_id=str(uuid4()), project_path=root, scan_response=response)
    global _SESSION
    _SESSION = state
    return state


def get_session() -> SessionState:
    if not _SESSION:
        raise RuntimeError("No active scan session. Run /scan first.")
    return _SESSION


def selected_actions(action_ids: list[str]) -> list[Action]:
    session = get_session()
    return filter_actions(session.scan_response.recommendations, set(action_ids))


def export_te2_script(action_ids: list[str]) -> str:
    return generate_te2_script(selected_actions(action_ids))


def export_bundle(action_ids: list[str], output_dir: Path) -> Path:
    session = get_session()
    review_root = output_dir / "review"
    review_root.mkdir(parents=True, exist_ok=True)

    script_path = review_root / "apply_changes.cs"
    script_path.write_text(export_te2_script(action_ids), encoding="utf-8")

    patched_root = create_patched_project_copy(session.project_path, review_root)

    report_md = review_root / "report.md"
    findings = session.scan_response.findings
    report_md.write_text(
        "\n".join(
            [
                "# PBI Reviewer Report",
                "",
                f"- Project: `{session.project_path}`",
                f"- Tables: {len(session.scan_response.model.tables)}",
                f"- Measures: {len(session.scan_response.model.measures)}",
                f"- Columns: {len(session.scan_response.model.columns)}",
                f"- Unused measures: {len(findings.unused_measures)}",
                f"- Unused columns: {len(findings.unused_columns)}",
                f"- Selected actions: {len(action_ids)}",
                "",
                "## Selected Action IDs",
                *[f"- {action_id}" for action_id in sorted(action_ids)],
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    audit_json = review_root / "audit.json"
    audit_json.write_text(
        json.dumps(
            {
                "session_id": session.session_id,
                "project_path": str(session.project_path),
                "selected_action_ids": sorted(action_ids),
                "findings": session.scan_response.findings.model_dump(),
                "recommendation_count": len(session.scan_response.recommendations),
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    return patched_root


def _tokens_from_roles(roles: list) -> set[str]:
    tokens: set[str] = set()
    for role in roles:
        for expression in getattr(role, "expressions", []):
            measures, columns = extract_dax_dependencies(expression)
            tokens.update(measures)
            tokens.update(columns)
    return tokens

