from decimal import Decimal

import pytest

from receipt_parser import (
    parse_amount,
    parse_quantity,
    interpret_item_numbers,
    validate_item,
    validate_receipt_total,
    extract_discount,
    extract_tax,
    extract_service_charge,
    calculate_expected_total,
    extract_financial_components,
    validate_financial_components,
    extract_merchant,
    extract_total,
    get_horizontal_gap,
)

from layout_analysis import (
    get_normalized_x_center
)


# ==========================================
# 1. TEST PARSE AMOUNT
# ==========================================

@pytest.mark.parametrize(
    "text, expected",
    [
        ("25000", 25000),
        ("25,000", 25000),
        ("25.000", 25000),
        ("Rp 25.000", 25000),
        ("DPP=20,646 PPN=2,477", None),
        ("abc", None),
        ("", None),
        ("1,5", None),
    ],
)
def test_parse_amount(text, expected):
    assert parse_amount(text) == expected


# ==========================================
# 2. TEST PARSE QUANTITY
# ==========================================

@pytest.mark.parametrize(
    "text, expected",
    [
        ("1", Decimal("1")),
        ("1.5", Decimal("1.5")),
        ("0.75", Decimal("0.75")),
        ("2.25", Decimal("2.25")),
        ("0", None),
        ("-1", None),
        ("abc", None),
    ],
)
def test_parse_quantity(text, expected):
    assert parse_quantity(text) == expected


# ==========================================
# 3. TEST NUMBER INTERPRETATION
# ==========================================

def test_single_number_uses_implicit_quantity():
    numbers = [
        {"text": "5000", "value": 5000},
    ]

    result = interpret_item_numbers(numbers)

    assert result["quantity"] == Decimal("1")
    assert result["unit_price"] is None
    assert result["subtotal"] == 5000
    assert result["interpretation_status"] == "IMPLICIT_QUANTITY"


def test_two_numbers_are_ambiguous():
    numbers = [
        {"text": "2", "value": 2},
        {"text": "5000", "value": 5000},
    ]

    result = interpret_item_numbers(numbers)

    assert result["quantity"] is None
    assert result["subtotal"] is None
    assert result["interpretation_status"] == "AMBIGUOUS"


def test_three_numbers_are_explicit():
    numbers = [
        {"text": "2", "value": 2},
        {"text": "5000", "value": 5000},
        {"text": "10000", "value": 10000},
    ]

    result = interpret_item_numbers(numbers)

    assert result["quantity"] == Decimal("2")
    assert result["unit_price"] == 5000
    assert result["subtotal"] == 10000
    assert result["interpretation_status"] == "EXPLICIT"


def test_invalid_number_is_unrecognized():
    numbers = [
        {
            "text": "DPP=20,646 PPN=2,477",
            "value": None,
        },
    ]

    result = interpret_item_numbers(numbers)

    assert result["interpretation_status"] == "UNRECOGNIZED"


# ==========================================
# 4. TEST ITEM VALIDATION
# ==========================================

def test_valid_item():
    item = {
        "quantity": Decimal("2"),
        "unit_price": 5000,
        "subtotal": 10000,
    }

    result = validate_item(item)

    assert result["is_valid"] is True
    assert result["validation_message"] is None


def test_invalid_item_subtotal():
    item = {
        "quantity": Decimal("2"),
        "unit_price": 5000,
        "subtotal": 9000,
    }

    result = validate_item(item)

    assert result["is_valid"] is False


def test_item_without_quantity_is_invalid():
    item = {
        "quantity": None,
        "unit_price": None,
        "subtotal": None,
    }

    result = validate_item(item)

    assert result["is_valid"] is False


# ==========================================
# 5. TEST RECEIPT TOTAL VALIDATION
# ==========================================

def test_receipt_total_matches_items():
    items = [
        {"subtotal": 10000},
        {"subtotal": 5000},
        {"subtotal": 5000},
    ]

    result = validate_receipt_total(items, 20000)

    assert result["status"] == "ITEMS_MATCH_TOTAL"
    assert result["items_subtotal"] == 20000
    assert result["receipt_total"] == 20000
    assert result["difference"] == 0


def test_receipt_total_has_difference():
    items = [
        {"subtotal": 10000},
        {"subtotal": 5000},
    ]

    result = validate_receipt_total(items, 20000)

    assert result["status"] == "ITEMS_DIFFER_FROM_TOTAL"
    assert result["items_subtotal"] == 15000
    assert result["receipt_total"] == 20000
    assert result["difference"] == 5000


def test_receipt_total_cannot_be_validated():
    items = [
        {"subtotal": 10000},
    ]

    result = validate_receipt_total(items, None)

    assert result["status"] == "CANNOT_COMPARE"


def test_receipt_with_missing_item_subtotal():
    items = [
        {"subtotal": 10000},
        {"subtotal": None},
    ]

    result = validate_receipt_total(items, 10000)

    assert result["status"] == "CANNOT_COMPARE"

def test_calculate_total_with_tax_added():
    result = calculate_expected_total(
        items_subtotal=100000,
        discount=10000,
        tax=9000,
        service_charge=5000,
        tax_included=False,
    )

    assert result["status"] == "CALCULATED"
    assert result["expected_total"] == 104000

def test_calculate_total_with_tax_included():
    result = calculate_expected_total(
        items_subtotal=100000,
        discount=10000,
        tax=9000,
        service_charge=5000,
        tax_included=True,
    )

    assert result["status"] == "CALCULATED"
    assert result["expected_total"] == 95000

def test_calculate_total_with_unknown_tax_treatment():
    result = calculate_expected_total(
        items_subtotal=100000,
        discount=10000,
        tax=9000,
        service_charge=5000,
        tax_included=None,
    )

    assert result["status"] == "CANNOT_CALCULATE"
    assert result["expected_total"] is None

def test_calculate_total_without_tax():
    result = calculate_expected_total(
        items_subtotal=100000,
        discount=10000,
        tax=0,
        service_charge=5000,
    )

    assert result["status"] == "CALCULATED"
    assert result["expected_total"] == 95000

def test_calculate_total_rejects_negative_values():
    result = calculate_expected_total(
        items_subtotal=100000,
        discount=-10000,
    )

    assert result["status"] == "INVALID_INPUT"

def test_calculate_total_rejects_excessive_discount():
    result = calculate_expected_total(
        items_subtotal=100000,
        discount=150000,
    )

    assert result["status"] == "INVALID_INPUT"

def test_extract_discount():
    rows = [
        [
            {"text": "DISKON : 10,000"},
        ],
    ]

    assert extract_discount(rows) == 10000

def test_extract_discount_with_alternative_label():
    rows = [
        [
            {"text": "POTONGAN 10.000"},
        ],
    ]

    assert extract_discount(rows) == 10000

def test_extract_tax():
    rows = [
        [
            {"text": "PPN=9,000"},
        ],
    ]

    assert extract_tax(rows) == 9000

def test_extract_tax_with_alternative_label():
    rows = [
        [
            {"text": "PAJAK : 9.000"},
        ],
    ]

    assert extract_tax(rows) == 9000

def test_extract_service_charge():
    rows = [
        [
            {"text": "SERVICE CHARGE : 5,000"},
        ],
    ]

    assert extract_service_charge(rows) == 5000

def test_extract_service_charge_with_alternative_label():
    rows = [
        [
            {"text": "BIAYA LAYANAN 5.000"},
        ],
    ]

    assert extract_service_charge(rows) == 5000

def test_missing_discount_returns_none():
    rows = [
        [
            {"text": "TOTAL 100,000"},
        ],
    ]

    assert extract_discount(rows) is None

def test_extract_tax_from_combined_dpp_ppn_row():
    rows = [
        [
            {"text": ": DPP= 20,646 PPN= 2,477"},
        ],
    ]

    assert extract_tax(rows) == 2477

def test_extract_all_financial_components():
    rows = [
        [{"text": "DISKON : 10,000"}],
        [{"text": "PPN : 9,000"}],
        [{"text": "SERVICE CHARGE : 5,000"}],
    ]

    result = extract_financial_components(rows)

    assert result == {
        "discount": 10000,
        "tax": 9000,
        "service_charge": 5000,
    }


def test_extract_financial_components_with_missing_value():
    rows = [
        [{"text": "PPN : 9,000"}],
        [{"text": "SERVICE CHARGE : 5,000"}],
    ]

    result = extract_financial_components(rows)

    assert result == {
        "discount": None,
        "tax": 9000,
        "service_charge": 5000,
    }


def test_validate_complete_financial_components():
    components = {
        "discount": 10000,
        "tax": 9000,
        "service_charge": 5000,
    }

    result = validate_financial_components(components)

    assert result["status"] == "COMPLETE"
    assert result["missing_components"] == []


def test_validate_incomplete_financial_components():
    components = {
        "discount": None,
        "tax": 9000,
        "service_charge": 5000,
    }

    result = validate_financial_components(components)

    assert result["status"] == "INCOMPLETE"
    assert result["missing_components"] == ["discount"]


def test_detect_indomaret():
    rows = [
        [{"text": "KONTAK@INDOMARET.CO.ID"}]
    ]

    assert extract_merchant(rows) == "INDOMARET"


def test_detect_alfamart():
    rows = [
        [{"text": "KONTAK@ALFAMART.CO.ID"}]
    ]

    assert extract_merchant(rows) == "ALFAMART"

def test_unknown_merchant():
    rows = [
        [{"text": "TOKO CONTOH"}]
    ]

    assert extract_merchant(rows) is None

def test_extract_indomaret_total():
    rows = [
        [{"text": "TOTAL BELANJA :"}],
        [{"text": "25,000"}],
    ]

    assert extract_total(rows, "INDOMARET") == 25000


def test_extract_alfamart_total():
    rows = [
        [{"text": "GRAND TOTAL :"}],
        [{"text": "75,000"}],
    ]

    assert extract_total(rows, "ALFAMART") == 75000


def test_extract_financial_components_by_merchant():
    rows = [
        [{"text": "DISKON : 10,000"}],
        [{"text": "PPN : 2,000"}],
        [{"text": "SERVICE CHARGE : 5,000"}],
    ]

    result = extract_financial_components(
        rows,
        "INDOMARET",
    )

    assert result == {
        "discount": 10000,
        "tax": 2000,
        "service_charge": 5000,
    }


def test_unknown_merchant_uses_fallback_labels():
    rows = [
        [{"text": "GRAND TOTAL :"}],
        [{"text": "30,000"}],
    ]

    assert extract_total(rows, None) == 30000

def test_three_numbers_with_valid_calculation():
    numeric_values = [
        {"text": "2", "value": 2},
        {"text": "15000", "value": 15000},
        {"text": "30000", "value": 30000},
    ]

    result = interpret_item_numbers(numeric_values)

    assert result["quantity"] == Decimal("2")
    assert result["unit_price"] == 15000
    assert result["subtotal"] == 30000
    assert result["interpretation_status"] == "EXPLICIT"


def test_three_numbers_with_invalid_calculation():
    numeric_values = [
        {"text": "2", "value": 2},
        {"text": "15000", "value": 15000},
        {"text": "25000", "value": 25000},
    ]

    result = interpret_item_numbers(numeric_values)

    assert result["quantity"] is None
    assert result["unit_price"] is None
    assert result["subtotal"] is None
    assert result["interpretation_status"] == "AMBIGUOUS"

def test_get_horizontal_gap():
    box_a = [100, 100, 150, 120]
    box_b = [170, 100, 220, 120]

    assert get_horizontal_gap(box_a, box_b) == 20


def test_get_horizontal_gap_overlapping():
    box_a = [100, 100, 180, 120]
    box_b = [150, 100, 220, 120]

    assert get_horizontal_gap(box_a, box_b) == 0

def test_get_normalized_x_center():
    box = [550, 100, 650, 120]

    result = get_normalized_x_center(
        box,
        image_width=1200,
    )

    assert result == 0.5


def test_normalized_x_center_rejects_invalid_width():
    box = [550, 100, 650, 120]

    try:
        get_normalized_x_center(box, 0)
    except ValueError:
        pass
    else:
        assert False, "Expected ValueError"




