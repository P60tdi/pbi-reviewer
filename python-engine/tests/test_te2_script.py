from pbi_reviewer_engine.core.actions import Action, ActionScope, ActionType
from pbi_reviewer_engine.gen.te2_script import generate_te2_script


def test_generate_te2_script_annotation_and_actions():
    actions = [
        Action(
            id="HideColumn:Sales_Secret",
            type=ActionType.hide_column,
            scope=[ActionScope.model],
            target={"table": "Sales", "column": "Secret"},
            reason="unused",
        ),
        Action(
            id="SetDisplayFolder:Sales_Total_Sales",
            type=ActionType.set_display_folder,
            scope=[ActionScope.model],
            target={"table": "Sales", "measure": "Total Sales"},
            params={"displayFolder": "Base Measures"},
            reason="folder",
        ),
    ]

    script = generate_te2_script(actions)
    assert "PBI_REVIEW" in script
    assert "Columns[\"Secret\"].IsHidden = true;" in script
    assert "DisplayFolder = @\"Base Measures\";" in script

