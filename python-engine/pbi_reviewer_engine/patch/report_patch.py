from __future__ import annotations

import shutil
from pathlib import Path


def create_patched_report_copy(project_path: Path, output_path: Path) -> Path:
    """
    MVP scaffold: copy report artifacts unchanged.
    Phase 2 can patch references for rename actions.
    """
    report_dirs = [p for p in project_path.rglob("*.Report") if p.is_dir()]
    output_path.mkdir(parents=True, exist_ok=True)
    copied_root = output_path / "report_patched"
    if copied_root.exists():
        shutil.rmtree(copied_root)
    copied_root.mkdir(parents=True, exist_ok=True)

    for report_dir in report_dirs:
        destination = copied_root / report_dir.name
        shutil.copytree(report_dir, destination, dirs_exist_ok=True)

    return copied_root

