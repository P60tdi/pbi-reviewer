# pbi-reviewer

Monorepo for a local/offline PBIP reviewer:

- `python-engine`: scans PBIP/TMDL, builds recommendations, exports TE2 scripts and review bundles.
- `vscode-ext`: VS Code command and webview for scanning and selecting actions.

## Quick start

### 1) Python engine

```powershell
cd python-engine
python -m venv .venv
.venv\Scripts\activate
pip install --upgrade pip
pip install -e .[dev]
uvicorn pbi_reviewer_engine.app:app --reload --port 8732
```

### 2) VS Code extension

```powershell
cd vscode-ext
npm install
npm run compile
```

Open `vscode-ext` in VS Code and press `F5` to launch the Extension Development Host.

Run command:

- `PBI Reviewer: Scan Project`

## Implemented MVP scope

- Scan TMDL model files for tables/columns/measures.
- Detect PBIP projects in workspace (`*.pbip`, `*.SemanticModel`).
- Scan `.Report` JSON artifacts for measure/column references.
- Basic transitive dependency expansion for measures.
- Include role-expression tokens in used object detection.
- Recommendations for:
  - delete unused measures
  - hide unused columns (skips relationship/sort-by protected columns)
  - display folder suggestions
  - format string suggestions
  - relationship candidates (matching `*ID` columns, medium risk)
- Export selected actions as Tabular Editor `.cs` script.
- Export review bundle: `review/apply_changes.cs`, `review/patched_project`, `review/report.md`, `review/audit.json`.

## API summary

- `GET /detect?workspace_path=C:\\workspace`
- `POST /scan` body: `{ "project_path": "C:\\path\\to\\pbip" }`
- `GET /recommendations`
- `POST /plan` body: `{ "action_ids": ["..."] }`
- `GET /export/te2-script?action_ids=...&action_ids=...`
- `GET /export/bundle?action_ids=...&action_ids=...`

## Notes

- This is an offline-first scaffold with conservative parsing and rule heuristics.
- Measure rename + report reference patching is intentionally left for phase 2.
