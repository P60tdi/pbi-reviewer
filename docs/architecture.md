# Architecture

## Flow

1. VS Code command sends `POST /scan`.
2. Python engine scans model + report artifacts.
3. Rule engine creates recommended actions.
4. UI presents checklist.
5. User-selected actions are planned and exported to TE2 C# script.

## Key modules

- `scan/model_scan.py`: TMDL object extraction.
- `scan/report_scan.py`: report token extraction from JSON.
- `scan/dependency_scan.py`: DAX token extraction + measure dependency closure.
- `rules/recommendations.py`: action suggestion rules.
- `gen/te2_script.py`: C# script generation.
- `patch/report_patch.py`: report-copy scaffold for patching workflows.
