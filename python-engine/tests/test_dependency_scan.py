from pbi_reviewer_engine.scan.dependency_scan import extract_dax_dependencies, resolve_transitive_measure_usage


def test_extract_dax_dependencies():
    dax = "DIVIDE([Total Sales], CALCULATE(SUM('Sales'[Amount]), ALL('Date'[Date])))"
    measures, columns = extract_dax_dependencies(dax)
    assert "[Total Sales]" in measures
    assert "Sales[Amount]" in columns
    assert "Date[Date]" in columns


def test_resolve_transitive_measure_usage():
    expressions = {
        "Sales[Total Sales]": "SUM('Sales'[Amount])",
        "Sales[Margin]": "[Total Sales] - [Total Cost]",
        "Sales[Total Cost]": "SUM('Sales'[Cost])",
    }
    used = resolve_transitive_measure_usage({"[Margin]"}, expressions)
    assert used == {"Sales[Margin]", "Sales[Total Sales]", "Sales[Total Cost]"}

