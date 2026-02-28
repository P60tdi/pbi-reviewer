# Architecture

## Flow

1. VS Code command sends `POST /scan`.
2. Python engine scans model + report artifacts.
3. Rule engine creates recommended actions.
4. UI presents checklist.
5. User-selected actions are planned and exported to TE2 C# script.

## Key modules

- `scan/semantic_scan.py`: TMDL/semantic object extraction.
- `scan/report_scan.py`: report token extraction from JSON.
- `scan/dax_dependencies.py`: DAX token extraction + measure dependency closure.
- `rules/*`: modular action suggestion rules.
- `gen/te2_script.py`: C# script generation.
- `patch/report_patch.py`: patched project copy scaffold for patching workflows.
