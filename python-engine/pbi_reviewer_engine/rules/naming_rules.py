from __future__ import annotations

import re

from pbi_reviewer_engine.core.actions import Action, ActionRisk, ActionScope, ActionType
from pbi_reviewer_engine.core.model import ModelObjectSummary

BAD_NAME_RE = re.compile(r"^(sales\d+|measure\d+|value|test|column\d+)$", re.IGNORECASE)


def build_naming_actions(model: ModelObjectSummary) -> list[Action]:
    actions: list[Action] = []
    for measure in sorted(model.measures):
        table, name = _split_ref(measure)
        if not BAD_NAME_RE.match(name):
            continue
        suggested = _suggest_name(name)
        actions.append(
            Action(
                id=f"RenameMeasure:{table}_{name}",
                type=ActionType.rename_measure,
                scope=[ActionScope.model, ActionScope.report],
                target={"table": table, "measure": name},
                params={"newName": suggested},
                reason="Name is too generic and harms model readability.",
                risk=ActionRisk.medium,
                confidence=0.63,
            )
        )
    return actions


def _suggest_name(original: str) -> str:
    lowered = original.lower()
    if lowered.startswith("sales"):
        return "Total Sales"
    if lowered.startswith("measure"):
        return "Business Metric"
    if lowered == "value":
        return "Metric Value"
    if lowered == "test":
        return "Validation Metric"
    if lowered.startswith("column"):
        return "Derived Metric"
    return original


def _split_ref(value: str) -> tuple[str, str]:
    return value[: value.index("[")], value[value.index("[") + 1 : -1]

