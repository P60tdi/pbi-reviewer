from __future__ import annotations

from pydantic import BaseModel, Field

from pbi_reviewer_engine.core.actions import Action


class ModelObjectSummary(BaseModel):
    tables: set[str] = Field(default_factory=set)
    measures: set[str] = Field(default_factory=set)
    columns: set[str] = Field(default_factory=set)
    measure_expressions: dict[str, str] = Field(default_factory=dict)
    measure_format_strings: dict[str, str] = Field(default_factory=dict)
    measure_display_folders: dict[str, str] = Field(default_factory=dict)
    relationship_columns: set[str] = Field(default_factory=set)
    sort_by_columns: set[str] = Field(default_factory=set)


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

