from __future__ import annotations

from typing import Iterable

from pbi_reviewer_engine.ai.ai_advisor import generate_ai_suggestions
from pbi_reviewer_engine.core.actions import Action
from pbi_reviewer_engine.core.contracts import ScanFindings
from pbi_reviewer_engine.core.model import ModelObjectSummary
from pbi_reviewer_engine.rules.folder_rules import build_display_folder_actions
from pbi_reviewer_engine.rules.formatting_rules import build_format_actions
from pbi_reviewer_engine.rules.relationship_rules import build_relationship_actions
from pbi_reviewer_engine.rules.unused_objects import build_unused_object_actions


def generate_recommendations(
    model: ModelObjectSummary,
    findings: ScanFindings,
    ai_enabled: bool = False,
) -> list[Action]:
    actions: list[Action] = []
    actions.extend(build_unused_object_actions(model, findings))
    actions.extend(build_display_folder_actions(model))
    actions.extend(build_format_actions(model))
    actions.extend(build_relationship_actions(model))
    actions.extend(generate_ai_suggestions(model, findings, enabled=ai_enabled))
    return dedupe_actions(actions)


def filter_actions(actions: Iterable[Action], action_ids: set[str]) -> list[Action]:
    return [action for action in actions if action.id in action_ids]


def dedupe_actions(actions: list[Action]) -> list[Action]:
    seen: set[str] = set()
    deduped: list[Action] = []
    for action in actions:
        if action.id in seen:
            continue
        seen.add(action.id)
        deduped.append(action)
    return deduped

