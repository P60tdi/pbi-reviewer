from __future__ import annotations

from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field


class ActionType(str, Enum):
    set_display_folder = "SetDisplayFolder"
    set_format_string = "SetFormatString"
    hide_column = "HideColumn"
    delete_unused_measure = "DeleteUnusedMeasure"
    rename_measure = "RenameMeasure"
    patch_report_references = "PatchReportReferences"
    create_relationship = "CreateRelationship"
    m_rewrite_suggestion = "MRewriteSuggestion"


class ActionScope(str, Enum):
    model = "model"
    report = "report"
    both = "both"


class ActionRisk(str, Enum):
    safe = "safe"
    medium = "medium"
    high = "high"


class Action(BaseModel):
    id: str
    type: ActionType
    scope: list[ActionScope] = Field(default_factory=lambda: [ActionScope.model])
    target: dict[str, Any] | str
    params: dict[str, Any] = Field(default_factory=dict)
    reason: str
    risk: ActionRisk = ActionRisk.safe
    confidence: float = Field(default=0.8, ge=0.0, le=1.0)


class ScanRequest(BaseModel):
    project_path: str
    ai_enabled: bool = False


class PlanRequest(BaseModel):
    action_ids: list[str]


ExportKind = Literal["te2-script", "bundle"]
