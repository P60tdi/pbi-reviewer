from __future__ import annotations

import shutil
from pathlib import Path


def create_patched_project_copy(project_path: Path, output_path: Path) -> Path:
    """
    MVP scaffold: copy the entire project unchanged.
    Phase 2 can patch report references for rename actions.
    """
    copied_root = output_path / "patched_project"
    if copied_root.exists():
        shutil.rmtree(copied_root)
    shutil.copytree(project_path, copied_root)
    return copied_root
