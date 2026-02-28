from __future__ import annotations

from pydantic import BaseModel, Field

from pbi_reviewer_engine.core.actions import Action
from pbi_reviewer_engine.core.model import ModelObjectSummary


class ScanFindings(BaseModel):
    used_measures: set[str] = Field(default_factory=set)
    used_columns: set[str] = Field(default_factory=set)
    unused_measures: set[str] = Field(default_factory=set)
    unused_columns: set[str] = Field(default_factory=set)


class ScanResponse(BaseModel):
    project_path: str
    model: ModelObjectSummary
    findings: ScanFindings
    recommendations: list[Action] = Field(default_factory=list)
