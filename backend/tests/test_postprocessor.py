from app.services.postprocessor import merge_and_validate, normalize_nps

EMPTY_META = {
    "drawing_no": "",
    "revision": "",
    "line_number": "",
    "nps": "",
    "material_class": "",
    "service": "",
}


def _valve_item(description: str = "Gate Valve, Flanged") -> dict:
    return {
        "category": "VALVE",
        "description": description,
        "size_nps": '6"',
        "schedule_rating": "CL150",
        "material_spec": "ASTM A216 WCB",
        "end_type": "FLGD",
        "quantity": 1,
        "unit": "EA",
    }


def _flange_item() -> dict:
    return {
        "category": "FLANGE",
        "description": "Weld-Neck Flange",
        "size_nps": '6"',
        "schedule_rating": "CL150",
        "material_spec": "ASTM A105",
        "end_type": "FLGD",
        "quantity": 1,
        "unit": "EA",
    }


def test_gasket_bolt_derivation():
    pass1 = {
        "drawing_meta": EMPTY_META,
        "items": [
            _valve_item("Flanged Valve A"),
            _valve_item("Flanged Valve B"),
        ],
    }
    result = merge_and_validate(pass1, {"items": []})

    gaskets = [item for item in result.items if item.category == "GASKET"]
    bolts = [item for item in result.items if item.category == "BOLT"]

    assert sum(int(item.quantity) for item in gaskets) == 4
    assert sum(int(item.quantity) for item in bolts) == 4
    assert result.summary.gaskets == 4
    assert result.summary.bolt_sets == 4


def test_flange_gasket_derivation():
    pass1 = {
        "drawing_meta": EMPTY_META,
        "items": [_flange_item(), _flange_item()],
    }
    result = merge_and_validate(pass1, {"items": []})

    gaskets = [item for item in result.items if item.category == "GASKET"]
    bolts = [item for item in result.items if item.category == "BOLT"]

    assert sum(int(item.quantity) for item in gaskets) == 2
    assert sum(int(item.quantity) for item in bolts) == 2
    assert result.summary.gaskets == 2
    assert result.summary.bolt_sets == 2


def test_nps_normalization():
    pass1 = {
        "drawing_meta": EMPTY_META,
        "items": [
            {
                "category": "FITTING",
                "description": "Elbow 90 Deg LR",
                "size_nps": "6 inch",
                "schedule_rating": "SCH 40",
                "material_spec": "A234 WPB",
                "end_type": "BW",
                "quantity": 1,
                "unit": "EA",
            }
        ],
    }
    result = merge_and_validate(pass1, {"items": []})
    assert result.items[0].size_nps == '6"'

    assert normalize_nps("6 inch") == '6"'


def test_sequential_item_no():
    pass1 = {
        "drawing_meta": EMPTY_META,
        "items": [
            _flange_item(),
            {
                "category": "FITTING",
                "description": "Elbow 90 Deg LR",
                "size_nps": '6"',
                "schedule_rating": "SCH 40",
                "material_spec": "A234 WPB",
                "end_type": "BW",
                "quantity": 1,
                "unit": "EA",
            },
        ],
    }
    result = merge_and_validate(pass1, {"items": []})

    item_numbers = [item.item_no for item in result.items]
    assert item_numbers[0] == 1
    assert item_numbers == list(range(1, len(result.items) + 1))


def test_summary_totals():
    pass1 = {
        "drawing_meta": EMPTY_META,
        "items": [
            {
                "category": "PIPE",
                "description": "Carbon Steel Pipe",
                "size_nps": '6"',
                "schedule_rating": "SCH 40",
                "material_spec": "ASTM A106 Gr.B",
                "end_type": "BW",
                "quantity": 1,
                "unit": "M",
                "length_m": 10.5,
            },
            {
                "category": "FITTING",
                "description": "Elbow 90 Deg LR",
                "size_nps": '6"',
                "schedule_rating": "SCH 40",
                "material_spec": "A234 WPB",
                "end_type": "BW",
                "quantity": 3,
                "unit": "EA",
            },
            _flange_item(),
        ],
    }
    result = merge_and_validate(pass1, {"items": []})

    assert result.summary.total_pipe_length_m == 10.5
    assert result.summary.fittings == 3
    assert result.summary.flanges == 1
    assert result.summary.gaskets == 1
    assert result.summary.bolt_sets == 1
