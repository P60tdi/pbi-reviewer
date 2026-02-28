from __future__ import annotations

from pbi_reviewer_engine.core.actions import Action, ActionRisk, ActionScope, ActionType
from pbi_reviewer_engine.core.contracts import ScanFindings
from pbi_reviewer_engine.core.model import ModelObjectSummary


def build_unused_object_actions(model: ModelObjectSummary, findings: ScanFindings) -> list[Action]:
    actions: list[Action] = []

    for measure in sorted(findings.unused_measures):
        table, measure_name = _split_ref(measure)
        actions.append(
            Action(
                id=f"DeleteUnusedMeasure:{table}_{measure_name}",
                type=ActionType.delete_unused_measure,
                scope=[ActionScope.model],
                target={"table": table, "measure": measure_name},
                reason="Unused by report artifacts, measure dependencies, and role expressions.",
                risk=ActionRisk.safe,
                confidence=0.92,
            )
        )

    protected_columns = model.relationship_columns | model.sort_by_columns | _hierarchy_columns(model)
    for column in sorted(findings.unused_columns):
        if column in protected_columns:
            continue
        table, column_name = _split_ref(column)
        actions.append(
            Action(
                id=f"HideColumn:{table}_{column_name}",
                type=ActionType.hide_column,
                scope=[ActionScope.model],
                target={"table": table, "column": column_name},
                reason="Unused by report artifacts and semantic dependencies.",
                risk=ActionRisk.safe,
                confidence=0.85,
            )
        )
    return actions


def _split_ref(value: str) -> tuple[str, str]:
    return value[: value.index("[")], value[value.index("[") + 1 : -1]


def _hierarchy_columns(model: ModelObjectSummary) -> set[str]:
    used: set[str] = set()
    for hierarchy in model.hierarchies:
        used.update(hierarchy.levels)
    return used

