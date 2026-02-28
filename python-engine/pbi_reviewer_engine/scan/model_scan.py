from __future__ import annotations

from pathlib import Path

from pbi_reviewer_engine.core.model import ModelObjectSummary
from pbi_reviewer_engine.scan.semantic_scan import scan_semantic_model


def scan_model_tmdl(project_path: Path) -> ModelObjectSummary:
    return scan_semantic_model(project_path)

