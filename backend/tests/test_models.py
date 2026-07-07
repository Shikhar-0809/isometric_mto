import pytest
from pydantic import ValidationError

from app.models.mto import MTOItem, MTOSummary


def test_mto_item_valid():
    item = MTOItem(
        item_no=1,
        category="FITTING",
        description="Elbow 90 Deg LR",
        size_nps='6"',
        schedule_rating="SCH 40",
        material_spec="A234 WPB",
        end_type="BW",
        quantity=2,
        unit="EA",
    )
    assert item.unit == "EA"


def test_mto_item_pipe_valid():
    item = MTOItem(
        item_no=1,
        category="PIPE",
        description="Carbon Steel Pipe",
        size_nps='6"',
        schedule_rating="SCH 40",
        material_spec="ASTM A106 Gr.B",
        end_type="BW",
        quantity=1,
        unit="M",
        length_m=12.45,
    )
    assert item.length_m == 12.45


def test_mto_item_invalid_category():
    with pytest.raises(ValidationError):
        MTOItem(
            item_no=1,
            category="WIDGET",
            description="Invalid",
            size_nps='6"',
            schedule_rating="SCH 40",
            material_spec="A106",
            end_type="BW",
            quantity=1,
            unit="EA",
        )


def test_mto_item_invalid_unit():
    with pytest.raises(ValidationError):
        MTOItem(
            item_no=1,
            category="FITTING",
            description="Elbow",
            size_nps='6"',
            schedule_rating="SCH 40",
            material_spec="A234",
            end_type="BW",
            quantity=1,
            unit="KG",
        )


def test_mto_item_invalid_end_type():
    with pytest.raises(ValidationError):
        MTOItem(
            item_no=1,
            category="FITTING",
            description="Elbow",
            size_nps='6"',
            schedule_rating="SCH 40",
            material_spec="A234",
            end_type="GLUED",
            quantity=1,
            unit="EA",
        )


def test_summary_fields():
    summary = MTOSummary(
        total_pipe_length_m=12.45,
        fittings=2,
        flanges=2,
        valves=1,
        gaskets=2,
        bolt_sets=2,
        field_welds=3,
    )
    assert isinstance(summary.total_pipe_length_m, float)
    assert isinstance(summary.fittings, int)
    assert isinstance(summary.flanges, int)
    assert isinstance(summary.valves, int)
    assert isinstance(summary.gaskets, int)
    assert isinstance(summary.bolt_sets, int)
    assert isinstance(summary.field_welds, int)
    assert summary.total_pipe_length_m == 12.45
    assert summary.fittings == 2
