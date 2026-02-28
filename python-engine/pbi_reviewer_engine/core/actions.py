from __future__ import annotations

from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field


class ActionType(str, Enum):
    set_measure_display_folder = "SetMeasureDisplayFolder"
    set_measure_format_string = "SetMeasureFormatString"
    hide_column = "HideColumn"
    delete_unused_measure = "DeleteUnusedMeasure"
    rename_measure = "RenameMeasure"
    patch_report_references = "PatchReportReferences"


class ActionScope(str, Enum):
    model = "model"
    report = "report"
    both = "both"


class ActionRisk(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


class Action(BaseModel):
    id: str
    type: ActionType
    scope: ActionScope
    target: str
    params: dict[str, Any] = Field(default_factory=dict)
    reason: str
    risk: ActionRisk = ActionRisk.low
    confidence: float = Field(default=0.8, ge=0.0, le=1.0)


class ScanRequest(BaseModel):
    project_path: str


class PlanRequest(BaseModel):
    action_ids: list[str]


ExportKind = Literal["te2-script", "bundle"]
