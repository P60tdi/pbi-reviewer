from __future__ import annotations

from pbi_reviewer_engine.core.actions import Action
from pbi_reviewer_engine.core.contracts import ScanFindings
from pbi_reviewer_engine.core.model import ModelObjectSummary
from pbi_reviewer_engine.rules.naming_rules import build_naming_actions


def generate_ai_suggestions(model: ModelObjectSummary, findings: ScanFindings, enabled: bool = False) -> list[Action]:
    """
    Offline-safe stub. When enabled, returns deterministic heuristic suggestions.
    """
    if not enabled:
        return []
    _ = findings
    return build_naming_actions(model)

