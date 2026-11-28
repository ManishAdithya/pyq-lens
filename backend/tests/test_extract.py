from app.extract import _lines_from_boxes


def box(x, y, w=50, h=20):
    return [[x, y], [x + w, y], [x + w, y + h], [x, y + h]]


def test_boxes_are_rebuilt_into_lines_in_reading_order():
    # Out of order, and the second word of line 1 sits slightly lower (tilted photo).
    items = [
        (box(10, 60), "2. What"),
        (box(70, 62), "is a TLB?"),
        (box(70, 13), "paging."),
        (box(10, 10), "1. Explain"),
    ]
    assert _lines_from_boxes(items) == "1. Explain paging.\n2. What is a TLB?"


def test_empty_boxes():
    assert _lines_from_boxes([]) == ""
    assert _lines_from_boxes([(box(0, 0), "  ")]) == ""
