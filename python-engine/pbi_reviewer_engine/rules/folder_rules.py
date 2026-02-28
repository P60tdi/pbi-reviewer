from __future__ import annotations

from pbi_reviewer_engine.core.actions import Action, ActionRisk, ActionScope, ActionType
from pbi_reviewer_engine.core.model import ModelObjectSummary


def build_display_folder_actions(model: ModelObjectSummary) -> list[Action]:
    actions: list[Action] = []
    for measure in sorted(model.measures):
        suggested = _suggest_folder(measure)
        if not suggested:
            continue
        if model.measure_display_folders.get(measure) == suggested:
            continue
        table, name = _split_ref(measure)
        actions.append(
            Action(
                id=f"SetDisplayFolder:{table}_{name}",
                type=ActionType.set_display_folder,
                scope=[ActionScope.model],
                target={"table": table, "measure": name},
                params={"displayFolder": suggested},
                reason="Folder recommendation inferred from naming convention.",
                risk=ActionRisk.safe,
                confidence=0.76,
            )
        )
    return actions


def _suggest_folder(measure: str) -> str | None:
    local_name = measure[measure.index("[") + 1 : -1]
    text = local_name.lower()
    if "date" in text or any(token in text for token in ("ytd", "mtd", "qtd", "time")):
        return "Time Intelligence"
    if "%" in local_name or "pct" in text or "percent" in text:
        return "KPIs"
    if text.startswith("total "):
        return "Base Measures"
    return None


def _split_ref(value: str) -> tuple[str, str]:
    return value[: value.index("[")], value[value.index("[") + 1 : -1]

