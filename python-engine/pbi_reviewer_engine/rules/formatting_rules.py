from __future__ import annotations

from pbi_reviewer_engine.core.actions import Action, ActionRisk, ActionScope, ActionType
from pbi_reviewer_engine.core.model import ModelObjectSummary


def build_format_actions(model: ModelObjectSummary) -> list[Action]:
    actions: list[Action] = []
    for measure in sorted(model.measures):
        expression = model.measure_expressions.get(measure, "").lower()
        current = model.measure_format_strings.get(measure, "")
        suggested = _suggest_format(measure, expression, current)
        if not suggested:
            continue
        table, name = _split_ref(measure)
        actions.append(
            Action(
                id=f"SetFormatString:{table}_{name}",
                type=ActionType.set_format_string,
                scope=[ActionScope.model],
                target={"table": table, "measure": name},
                params={"formatString": suggested},
                reason="Format string recommendation inferred from DAX expression and naming.",
                risk=ActionRisk.safe,
                confidence=0.72,
            )
        )
    return actions


def _suggest_format(measure: str, expression: str, current: str) -> str | None:
    if current:
        return None

    name = measure[measure.index("[") + 1 : -1].lower()
    if "divide(" in expression or "%" in name or "percent" in name or "pct" in name:
        return "0.00%"
    if "count" in name or "count(" in expression:
        return "#,0"
    if any(token in name for token in ("amount", "revenue", "cost", "sales")):
        return "$#,0.00;($#,0.00);$#,0.00"
    return None


def _split_ref(value: str) -> tuple[str, str]:
    return value[: value.index("[")], value[value.index("[") + 1 : -1]

