from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, PlainTextResponse
from pydantic import BaseModel

from pbi_reviewer_engine.core.actions import PlanRequest, ScanRequest
from pbi_reviewer_engine.core.service import (
    detect_pbip_projects,
    export_bundle,
    export_te2_script,
    get_session,
    run_scan,
    selected_actions,
)

app = FastAPI(title="pbi-reviewer-engine", version="0.1.0")


class PlanResponse(BaseModel):
    ordered_action_ids: list[str]


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/detect")
def detect(workspace_path: str) -> dict[str, list[str]]:
    return {"projects": detect_pbip_projects(workspace_path)}


@app.post("/scan")
def scan_project(req: ScanRequest) -> dict:
    try:
        state = run_scan(req.project_path, ai_enabled=req.ai_enabled)
    except Exception as exc:  # pragma: no cover
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"session_id": state.session_id, **state.scan_response.model_dump()}


@app.get("/recommendations")
def get_recommendations() -> dict:
    state = get_session()
    return {
        "session_id": state.session_id,
        "recommendations": [a.model_dump() for a in state.scan_response.recommendations],
    }


@app.post("/plan", response_model=PlanResponse)
def plan_actions(req: PlanRequest) -> PlanResponse:
    actions = selected_actions(req.action_ids)
    ordered = sorted(actions, key=lambda a: (a.risk.value, a.type.value, json.dumps(a.target, sort_keys=True)))
    return PlanResponse(ordered_action_ids=[action.id for action in ordered])


@app.get("/export/te2-script", response_class=PlainTextResponse)
def te2_script(action_ids: Annotated[list[str], Query()] = []) -> str:
    if not action_ids:
        return ""
    return export_te2_script(action_ids)


@app.get("/export/bundle")
def bundle(action_ids: Annotated[list[str], Query()] = []):
    if not action_ids:
        raise HTTPException(status_code=400, detail="action_ids query parameter is required")

    temp_path = Path.cwd() / ".pbi_reviewer_exports" / datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    export_bundle(action_ids, temp_path)
    zip_base = str(temp_path / "pbi-reviewer-bundle")
    archive_path = shutil.make_archive(zip_base, "zip", temp_path)

    response = FileResponse(
        path=archive_path,
        media_type="application/zip",
        filename="pbi-reviewer-bundle.zip",
    )
    return response
