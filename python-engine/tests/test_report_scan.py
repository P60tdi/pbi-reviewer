import json

from pbi_reviewer_engine.scan.report_scan import scan_report_references


def test_scan_report_references(tmp_path):
    report_dir = tmp_path / "MyReport.Report"
    report_dir.mkdir()
    payload = {
        "visualContainer": {
            "query": "SUM('Sales'[Amount])",
            "filter": "[Total Sales] > 0",
            "axis": "Date[Date]",
        }
    }
    (report_dir / "page.json").write_text(json.dumps(payload), encoding="utf-8")

    tokens = scan_report_references(tmp_path)
    assert "Sales[Amount]" in tokens
    assert "[Total Sales]" in tokens
    assert "Date[Date]" in tokens

