from pbi_reviewer_engine.core.service import detect_pbip_projects


def test_detect_pbip_projects(tmp_path):
    (tmp_path / "A").mkdir()
    (tmp_path / "A" / "model.pbip").write_text("{}", encoding="utf-8")

    (tmp_path / "B").mkdir()
    (tmp_path / "B" / "Inventory.SemanticModel").mkdir()

    detected = detect_pbip_projects(str(tmp_path))
    assert str(tmp_path / "A") in detected
    assert str(tmp_path / "B") in detected

