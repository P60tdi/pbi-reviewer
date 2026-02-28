from __future__ import annotations

from collections import defaultdict

from pbi_reviewer_engine.core.actions import Action, ActionRisk, ActionScope, ActionType
from pbi_reviewer_engine.core.model import ModelObjectSummary


def build_relationship_actions(model: ModelObjectSummary) -> list[Action]:
    existing = {(r.from_column, r.to_column) for r in model.relationships}
    by_col_name: dict[str, list[str]] = defaultdict(list)
    for col in model.columns:
        _, col_name = _split_ref(col)
        by_col_name[col_name.lower()].append(col)

    actions: list[Action] = []
    for col_name, refs in sorted(by_col_name.items()):
        if len(refs) < 2 or not col_name.endswith("id"):
            continue
        first, second = refs[0], refs[1]
        if (first, second) in existing or (second, first) in existing:
            continue

        ft, fc = _split_ref(first)
        tt, tc = _split_ref(second)
        actions.append(
            Action(
                id=f"CreateRelationship:{ft}_{fc}_to_{tt}_{tc}",
                type=ActionType.create_relationship,
                scope=[ActionScope.model],
                target={"fromTable": ft, "fromColumn": fc, "toTable": tt, "toColumn": tc},
                reason="Potential relationship inferred from matching ID column names.",
                risk=ActionRisk.medium,
                confidence=0.55,
            )
        )
    return actions


def _split_ref(value: str) -> tuple[str, str]:
    return value[: value.index("[")], value[value.index("[") + 1 : -1]

