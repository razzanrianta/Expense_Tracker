from layout_analysis import (
    calculate_row_tolerance,
    group_texts_into_rows,
    get_vertical_overlap_ratio,
    get_vertical_gap,
    group_rows_into_blocks
)


def make_element(text, x, y, width=50, height=20):
    return {
        "text": text,
        "confidence": 0.99,
        "box": [
            x,
            y,
            x + width,
            y + height,
        ],
    }


def test_calculate_row_tolerance():
    elements = [
        make_element("A", 0, 100, height=20),
        make_element("B", 100, 100, height=22),
        make_element("C", 200, 100, height=18),
    ]

    result = calculate_row_tolerance(elements)

    assert result == 15.0


def test_calculate_row_tolerance_with_empty_elements():
    assert calculate_row_tolerance([]) == 0.0


def test_group_texts_into_rows():
    elements = [
        make_element("TOTAL", 100, 100),
        make_element("25,000", 300, 103),
        make_element("NON TUNAI", 100, 140),
        make_element("25,000", 300, 143),
    ]

    rows = group_texts_into_rows(elements)

    assert len(rows) == 2

    assert [item["text"] for item in rows[0]] == [
        "TOTAL",
        "25,000",
    ]

    assert [item["text"] for item in rows[1]] == [
        "NON TUNAI",
        "25,000",
    ]


def test_group_texts_sorts_elements_left_to_right():
    elements = [
        make_element("25,000", 300, 100),
        make_element("TOTAL", 100, 100),
    ]

    rows = group_texts_into_rows(elements)

    assert [item["text"] for item in rows[0]] == [
        "TOTAL",
        "25,000",
    ]


def test_vertical_overlap_full():
    box_a = [100, 100, 200, 120]
    box_b = [250, 100, 350, 120]

    result = get_vertical_overlap_ratio(box_a, box_b)

    assert result == 1.0


def test_vertical_overlap_partial():
    box_a = [100, 100, 200, 120]
    box_b = [250, 110, 350, 130]

    result = get_vertical_overlap_ratio(box_a, box_b)

    assert result == 0.5


def test_vertical_overlap_none():
    box_a = [100, 100, 200, 120]
    box_b = [250, 140, 350, 160]

    result = get_vertical_overlap_ratio(box_a, box_b)

    assert result == 0.0


def test_vertical_overlap_invalid_height():
    box_a = [100, 100, 200, 100]
    box_b = [250, 100, 350, 120]

    result = get_vertical_overlap_ratio(box_a, box_b)

    assert result == 0.0

def test_group_different_text_heights():
    elements = [
        make_element("PRODUCT", 100, 100, height=10),
        make_element("1", 300, 105, height=30),
        make_element("PRICE", 400, 100, height=10),
    ]

    rows = group_texts_into_rows(elements)

    assert len(rows) == 1

def test_vertical_gap_between_boxes():
    box_a = [100, 100, 200, 120]
    box_b = [100, 130, 200, 150]

    assert get_vertical_gap(box_a, box_b) == 10


def test_vertical_gap_when_boxes_overlap():
    box_a = [100, 100, 200, 130]
    box_b = [100, 120, 200, 150]

    assert get_vertical_gap(box_a, box_b) == 0


def test_vertical_gap_when_box_order_is_reversed():
    box_a = [100, 130, 200, 150]
    box_b = [100, 100, 200, 120]

    assert get_vertical_gap(box_a, box_b) == 10

def test_group_rows_with_small_vertical_gap():
    rows = [
        [
            {
                "text": "NASI GORENG",
                "box": [100, 100, 250, 120],
                "confidence": 0.99,
            }
        ],
        [
            {
                "text": "LEVEL PEDAS 2",
                "box": [100, 130, 250, 150],
                "confidence": 0.99,
            }
        ],
    ]

    blocks = group_rows_into_blocks(rows)

    assert len(blocks) == 1
    assert len(blocks[0]) == 2


def test_group_rows_with_large_vertical_gap():
    rows = [
        [
            {
                "text": "NASI GORENG",
                "box": [100, 100, 250, 120],
                "confidence": 0.99,
            }
        ],
        [
            {
                "text": "ES TEH",
                "box": [100, 200, 250, 220],
                "confidence": 0.99,
            }
        ],
    ]

    blocks = group_rows_into_blocks(rows)

    assert len(blocks) == 2


def test_grouping_is_scale_adaptive():
    rows = [
        [
            {
                "text": "NASI GORENG",
                "box": [200, 200, 500, 240],
                "confidence": 0.99,
            }
        ],
        [
            {
                "text": "LEVEL PEDAS 2",
                "box": [200, 260, 500, 300],
                "confidence": 0.99,
            }
        ],
    ]

    blocks = group_rows_into_blocks(rows)

    assert len(blocks) == 1


