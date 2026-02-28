from __future__ import annotations

from pydantic import BaseModel, Field


class Relationship(BaseModel):
    from_column: str
    to_column: str


class Hierarchy(BaseModel):
    table: str
    name: str
    levels: list[str] = Field(default_factory=list)


class RoleDefinition(BaseModel):
    name: str
    expressions: list[str] = Field(default_factory=list)


class CalcGroupDefinition(BaseModel):
    table: str
    items: list[str] = Field(default_factory=list)


class ModelObjectSummary(BaseModel):
    tables: set[str] = Field(default_factory=set)
    measures: set[str] = Field(default_factory=set)
    columns: set[str] = Field(default_factory=set)
    relationships: list[Relationship] = Field(default_factory=list)
    hierarchies: list[Hierarchy] = Field(default_factory=list)
    roles: list[RoleDefinition] = Field(default_factory=list)
    calculation_groups: list[CalcGroupDefinition] = Field(default_factory=list)
    measure_expressions: dict[str, str] = Field(default_factory=dict)
    measure_format_strings: dict[str, str] = Field(default_factory=dict)
    measure_display_folders: dict[str, str] = Field(default_factory=dict)
    relationship_columns: set[str] = Field(default_factory=set)
    sort_by_columns: set[str] = Field(default_factory=set)

