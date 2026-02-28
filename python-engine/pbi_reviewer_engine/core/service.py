from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from pbi_reviewer_engine.core.actions import Action
from pbi_reviewer_engine.core.contracts import ModelObjectSummary, ScanFindings, ScanResponse
from pbi_reviewer_engine.gen.te2_script import generate_te2_script
from pbi_reviewer_engine.patch.report_patch import create_patched_report_copy
from pbi_reviewer_engine.rules.recommendations import filter_actions, generate_recommendations
from pbi_reviewer_engine.scan.dependency_scan import extract_dax_dependencies, resolve_transitive_measure_usage
from pbi_reviewer_engine.scan.model_scan import scan_model_tmdl
from pbi_reviewer_engine.scan.report_scan import scan_report_references


@dataclass
class SessionState:
    session_id: str
    project_path: Path
    scan_response: ScanResponse


_SESSION: SessionState | None = None


def run_scan(project_path: str) -> SessionState:
    root = Path(project_path).resolve()
    model = scan_model_tmdl(root)
    report_tokens = scan_report_references(root)

    report_used_measures = {token for token in report_tokens if token.startswith("[")}
    report_used_columns = {token for token in report_tokens if token and not token.startswith("[")}

    transitive_measures = resolve_transitive_measure_usage(report_used_measures, model.measure_expressions)
    transitive_columns = set(report_used_columns)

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
    recommendations = generate_recommendations(model, findings)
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
    output_dir.mkdir(parents=True, exist_ok=True)

    script_path = output_dir / "apply_actions.cs"
    script_path.write_text(export_te2_script(action_ids), encoding="utf-8")

    report_copy = create_patched_report_copy(session.project_path, output_dir)

    report_md = output_dir / "review_report.md"
    findings = session.scan_response.findings
    report_md.write_text(
        "\n".join(
            [
                "# PBI Reviewer Report",
                "",
                f"- Project: `{session.project_path}`",
                f"- Unused measures: {len(findings.unused_measures)}",
                f"- Unused columns: {len(findings.unused_columns)}",
                f"- Selected actions: {len(action_ids)}",
                "",
                "## Selected Action IDs",
                *[f"- {action_id}" for action_id in action_ids],
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    return report_copy

