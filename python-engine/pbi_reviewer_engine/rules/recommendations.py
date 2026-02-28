from __future__ import annotations

import re
from typing import Iterable

from pbi_reviewer_engine.core.actions import Action, ActionRisk, ActionScope, ActionType
from pbi_reviewer_engine.core.contracts import ModelObjectSummary, ScanFindings


def _action_id(action_type: ActionType, target: str) -> str:
    safe_target = re.sub(r"[^A-Za-z0-9_\-]+", "_", target).strip("_")
    return f"{action_type.value}:{safe_target}"


def _display_folder_for_measure(measure_fq: str) -> str | None:
    local_name = measure_fq[measure_fq.index("[") + 1 : -1]
    if "%" in local_name or "pct" in local_name.lower() or "percent" in local_name.lower():
        return r"KPIs\Percent"
    if any(token in local_name.lower() for token in ("ytd", "mtd", "qtd", "time", "date")):
        return "Time Intelligence"
    if local_name.lower().startswith("total "):
        return "Totals"
    return None


def _format_string_suggestion(measure_fq: str, current_format: str | None) -> str | None:
    local_name = measure_fq[measure_fq.index("[") + 1 : -1].lower()
    if current_format:
        return None
    if "%" in local_name or "percent" in local_name or "pct" in local_name:
        return "0.00%"
    if any(token in local_name for token in ("amount", "revenue", "cost", "sales")):
        return "$#,0.00;($#,0.00);$#,0.00"
    return None


def generate_recommendations(model: ModelObjectSummary, findings: ScanFindings) -> list[Action]:
    actions: list[Action] = []

    for measure in sorted(findings.unused_measures):
        actions.append(
            Action(
                id=_action_id(ActionType.delete_unused_measure, measure),
                type=ActionType.delete_unused_measure,
                scope=ActionScope.model,
                target=measure,
                reason="Measure is not referenced by report artifacts or dependent measures.",
                risk=ActionRisk.medium,
                confidence=0.9,
            )
        )

    protected_columns = model.relationship_columns | model.sort_by_columns
    for column in sorted(findings.unused_columns):
        if column in protected_columns:
            continue
        actions.append(
            Action(
                id=_action_id(ActionType.hide_column, column),
                type=ActionType.hide_column,
                scope=ActionScope.model,
                target=column,
                reason="Column appears unused in report and dependency graph.",
                risk=ActionRisk.low,
                confidence=0.8,
            )
        )

    for measure in sorted(model.measures):
        suggested_folder = _display_folder_for_measure(measure)
        if suggested_folder and model.measure_display_folders.get(measure) != suggested_folder:
            actions.append(
                Action(
                    id=_action_id(ActionType.set_measure_display_folder, measure),
                    type=ActionType.set_measure_display_folder,
                    scope=ActionScope.model,
                    target=measure,
                    params={"displayFolder": suggested_folder},
                    reason="Suggested folder based on measure naming convention.",
                    risk=ActionRisk.low,
                    confidence=0.75,
                )
            )

        suggested_format = _format_string_suggestion(measure, model.measure_format_strings.get(measure))
        if suggested_format:
            actions.append(
                Action(
                    id=_action_id(ActionType.set_measure_format_string, measure),
                    type=ActionType.set_measure_format_string,
                    scope=ActionScope.model,
                    target=measure,
                    params={"formatString": suggested_format},
                    reason="Suggested format string inferred from measure naming.",
                    risk=ActionRisk.low,
                    confidence=0.7,
                )
            )

    return actions


def filter_actions(actions: Iterable[Action], action_ids: set[str]) -> list[Action]:
    return [action for action in actions if action.id in action_ids]

