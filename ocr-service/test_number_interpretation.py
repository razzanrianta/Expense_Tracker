from decimal import Decimal

from receipt_parser import (
    parse_amount,
    interpret_item_numbers,
)


# Test 1: Satu angka, quantity implisit.
case_a = [
    {"text": "5000", "value": parse_amount("5000")},
]

# Test 2: Dua angka, ambigu.
case_b = [
    {"text": "2", "value": parse_amount("2")},
    {"text": "5000", "value": parse_amount("5000")},
]

# Test 3: Tiga angka, quantity + unit price + subtotal.
case_c = [
    {"text": "2", "value": parse_amount("2")},
    {"text": "5000", "value": parse_amount("5000")},
    {"text": "10000", "value": parse_amount("10000")},
]

# Test 4: Format angka tidak valid.
case_d = [
    {"text": "DPP=20,646 PPN=2,477", "value": parse_amount(
        "DPP=20,646 PPN=2,477"
    )},
]


for name, case in [
    ("CASE A", case_a),
    ("CASE B", case_b),
    ("CASE C", case_c),
    ("CASE D", case_d),
]:
    print(f"\n{name}")
    print(interpret_item_numbers(case))