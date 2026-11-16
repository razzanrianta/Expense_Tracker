import re
from datetime import datetime
from decimal import Decimal, InvalidOperation
from merchant_profiles import MERCHANT_PROFILES
from layout_analysis import get_x_center

def normalize_text(text: str) -> str:
    """
    Normalize OCR text for easier parsing.
    """

    # Remove leading and trailing whitespace
    text = text.strip()

    # Convert to uppercase
    text = text.upper()

    # Replace multiple whitespace characters with one space
    text = re.sub(r"\s+", " ", text)

    return text

def parse_amount(text: str) -> int | None:
    normalized = text.strip().upper()

    # Hilangkan prefix mata uang jika ada.
    normalized = re.sub(r"^RP\s*", "", normalized)

    # Terima angka biasa atau angka dengan pemisah ribuan.
    pattern = r"(?:\d{1,3}(?:[.,]\d{3})+|\d+)"

    if not re.fullmatch(pattern, normalized):
        return None

    # Untuk nominal IDR, titik dan koma dianggap pemisah ribuan.
    digits = normalized.replace(".", "").replace(",", "")

    return int(digits)

def extract_total(
    rows: list[list[dict]],
    merchant_name: str | None = None,
) -> int | None:
    profile = get_merchant_profile(merchant_name)

    labels = profile.get(
        "total_labels",
        ["GRAND TOTAL", "TOTAL BELANJA"],
    )

    label_pattern = "|".join(
        re.escape(label)
        for label in labels
    )

    pattern = re.compile(
        rf"\b(?:{label_pattern})\b",
        re.IGNORECASE,
    )

    for index, row in enumerate(rows):
        row_text = " ".join(
            item["text"] for item in row
        )

        if not pattern.search(normalize_text(row_text)):
            continue

        # Cari nominal pada baris yang sama.
        for item in row:
            amount = parse_amount(item["text"])

            if amount is not None and amount > 0:
                return amount

        # Jika tidak ditemukan, periksa baris berikutnya.
        if index + 1 < len(rows):
            for item in rows[index + 1]:
                amount = parse_amount(item["text"])

                if amount is not None and amount > 0:
                    return amount

    return None

def extract_transaction_date(rows: list[list[dict]]) -> str | None:
    """
    Extract transaction date and time.
    Expected format: DD.MM.YY-HH:MM
    """

    pattern = re.compile(
        r"\b(\d{2}\.\d{2}\.\d{2})-(\d{2}:\d{2})\b"
    )

    for row in rows:
        for item in row:
            match = pattern.search(item["text"])

            if not match:
                continue

            date_part, time_part = match.groups()
            raw_datetime = f"{date_part}-{time_part}"

            try:
                parsed = datetime.strptime(
                    raw_datetime,
                    "%d.%m.%y-%H:%M",
                )

                return parsed.isoformat()

            except ValueError:
                continue

    return None

def extract_merchant(rows: list[list[dict]]) -> str | None:
    all_text = " ".join(
        item["text"]
        for row in rows
        for item in row
    )

    normalized = normalize_text(all_text)

    for merchant, profile in MERCHANT_PROFILES.items():
        for signature in profile["signatures"]:
            if signature in normalized:
                return merchant

    return None

def parse_receipt(rows: list[list[dict]]) -> dict:
    merchant_name = extract_merchant(rows)

    transaction_date = extract_transaction_date(rows)

    total_amount = extract_total(
        rows,
        merchant_name,
    )

    items = extract_items(rows)

    total_validation = validate_receipt_total(
        items,
        total_amount,
    )

    financial_components = extract_financial_components(
        rows,
        merchant_name,
    )

    financial_validation = validate_financial_components(
        financial_components
    )

    return {
        "merchant_name": merchant_name,
        "transaction_date": transaction_date,
        "total_amount": total_amount,
        "financial_components": financial_components,
        "financial_validation": financial_validation,
        "items": items,
        "total_validation": total_validation,
    }

def is_non_item_row(row: list[dict]) -> bool:
    row_text = normalize_text(
        " ".join(item["text"] for item in row)
    )

    excluded_keywords = [
        "TOTAL",
        "SUBTOTAL",
        "NON TUNAI",
        "TUNAI",
        "DPP",
        "PPN",
        "PAJAK",
        "DISKON",
        "KEMBALI",
        "PURCHASE",
        "LAYANAN",
        "KONTAK",
        "TELP",
        "SMS",
        "GRATIS",
    ]

    return any(
        keyword in row_text
        for keyword in excluded_keywords
    )

def get_horizontal_gap(box_a: list, box_b: list) -> float:
    a_left, _, a_right, _ = box_a
    b_left, _, b_right, _ = box_b

    if a_right < b_left:
        return b_left - a_right

    if b_right < a_left:
        return a_left - b_right

    return 0.0

def extract_items(rows: list[list[dict]]) -> list[dict]:
    items = []

    for row in rows:
        if is_non_item_row(row):
            continue

        sorted_row = sorted(
            row,
            key=lambda item: get_x_center(item["box"])
        )

        product_parts = []
        numeric_parts = []

        for element in sorted_row:
            text = element["text"].strip()

            amount = parse_amount(text)

            # Anggap teks sebagai angka jika seluruh isinya
            # merupakan angka atau pemisah angka.
            if re.fullmatch(r"[\d.,]+", text):
                numeric_parts.append({
                    "text": text,
                    "value": amount,
                })
            else:
                product_parts.append(text)

        if not product_parts or not numeric_parts:
            continue

        product_name = " ".join(product_parts)

        interpreted_numbers = interpret_item_numbers(numeric_parts)

        source_text = " ".join(
            element["text"]
            for element in sorted_row
        )

        source_confidence = (
            sum(element["confidence"] for element in sorted_row)
            / len(sorted_row)
        )

        item = {
            "name": product_name,
            **interpreted_numbers,
            "source": {
                "text": source_text,
                "confidence": source_confidence,
            },
        }

        validation = validate_item(item)

        items.append({
            **item,
            **validation,
        })

    return items

def interpret_item_numbers(numeric_values: list[dict]) -> dict:
    empty_result = {
        "quantity": None,
        "unit_price": None,
        "subtotal": None,
        "interpretation_status": "UNRECOGNIZED",
    }

    if not numeric_values:
        return empty_result

    # Pola satu angka:
    # Nama item + subtotal
    if len(numeric_values) == 1:
        subtotal = numeric_values[0]["value"]

        if subtotal is None:
            return empty_result

        return {
            "quantity": Decimal("1"),
            "unit_price": None,
            "subtotal": subtotal,
            "interpretation_status": "IMPLICIT_QUANTITY",
        }

    # Pola dua angka belum bisa dipastikan.
    if len(numeric_values) == 2:
        return {
            "quantity": None,
            "unit_price": None,
            "subtotal": None,
            "interpretation_status": "AMBIGUOUS",
        }

    # Pola tiga angka:
    # Quantity + unit price + subtotal
    # three numbers: quantity + unit price + subtotal
    if len(numeric_values) == 3:
        quantity = parse_quantity(numeric_values[0]["text"])
        unit_price = numeric_values[1]["value"]
        subtotal = numeric_values[2]["value"]

        if (
            quantity is None
            or unit_price is None
            or subtotal is None
        ):
            return empty_result

        expected_subtotal = quantity * unit_price

        if expected_subtotal != subtotal:
            return {
                **empty_result,
                "interpretation_status": "AMBIGUOUS",
            }

        return {
            "quantity": quantity,
            "unit_price": unit_price,
            "subtotal": subtotal,
            "interpretation_status": "EXPLICIT",
        }

    # Pola yang lebih kompleks belum didukung.
    return {
        **empty_result,
        "interpretation_status": "AMBIGUOUS",
    }

def validate_item(item: dict) -> dict:
    quantity = item["quantity"]
    unit_price = item["unit_price"]
    subtotal = item["subtotal"]

    if subtotal is None:
        return {
            "is_valid": False,
            "validation_message": "Subtotal tidak ditemukan",
        }

    if quantity is None or quantity <= 0:
        return {
            "is_valid": False,
            "validation_message": "Quantity tidak valid",
        }

    if unit_price is not None:
        expected_subtotal = quantity * unit_price

        if expected_subtotal != subtotal:
            return {
                "is_valid": False,
                "validation_message": (
                    "Quantity x unit price tidak sama dengan subtotal"
                ),
            }

    return {
        "is_valid": True,
        "validation_message": None,
    }

def parse_quantity(text: str) -> Decimal | None:
    normalized = text.strip().replace(",", ".")

    try:
        quantity = Decimal(normalized)
    except InvalidOperation:
        return None

    if not quantity.is_finite() or quantity <= 0:
        return None

    return quantity

def validate_receipt_total(
    items: list[dict],
    total_amount: int | None,
) -> dict:
    if total_amount is None:
        return {
            "status": "CANNOT_COMPARE",
            "items_subtotal": None,
            "receipt_total": None,
            "difference": None,
            "message": "Total transaksi tidak ditemukan",
        }

    if not items:
        return {
            "status": "CANNOT_COMPARE",
            "items_subtotal": None,
            "receipt_total": total_amount,
            "difference": None,
            "message": "Tidak ada item yang berhasil diekstrak",
        }

    if any(item["subtotal"] is None for item in items):
        return {
            "status": "CANNOT_COMPARE",
            "items_subtotal": None,
            "receipt_total": total_amount,
            "difference": None,
            "message": "Ada item yang tidak memiliki subtotal",
        }

    items_subtotal = sum(
        item["subtotal"] for item in items
    )

    difference = total_amount - items_subtotal

    if difference == 0:
        return {
            "status": "ITEMS_MATCH_TOTAL",
            "items_subtotal": items_subtotal,
            "receipt_total": total_amount,
            "difference": 0,
            "message": "Subtotal item sama dengan total transaksi",
        }

    return {
        "status": "ITEMS_DIFFER_FROM_TOTAL",
        "items_subtotal": items_subtotal,
        "receipt_total": total_amount,
        "difference": difference,
        "message": "Subtotal item berbeda dari total transaksi",
    }

def calculate_expected_total(
    items_subtotal: int,
    discount: int = 0,
    tax: int = 0,
    service_charge: int = 0,
    tax_included: bool | None = None,
) -> dict:
    if any(
        value < 0
        for value in [
            items_subtotal,
            discount,
            tax,
            service_charge,
        ]
    ):
        return {
            "status": "INVALID_INPUT",
            "expected_total": None,
            "message": "Komponen nominal tidak boleh negatif",
        }

    if discount > items_subtotal:
        return {
            "status": "INVALID_INPUT",
            "expected_total": None,
            "message": "Diskon melebihi subtotal item",
        }

    if tax > 0 and tax_included is None:
        return {
            "status": "CANNOT_CALCULATE",
            "expected_total": None,
            "message": "Status pajak belum diketahui",
        }

    expected_total = items_subtotal - discount

    if not tax_included:
        expected_total += tax

    expected_total += service_charge

    return {
        "status": "CALCULATED",
        "expected_total": expected_total,
        "message": "Total transaksi berhasil dihitung",
    }

def extract_labeled_amount(
    rows: list[list[dict]],
    labels: list[str],
) -> int | None:
    number_pattern = r"(?:\d{1,3}(?:[.,]\d{3})+|\d+)"

    label_pattern = "|".join(
        re.escape(label)
        for label in labels
    )

    pattern = re.compile(
        rf"\b(?:{label_pattern})\b"
        rf"\s*[:=]?\s*"
        rf"(?:RP\s*)?"
        rf"({number_pattern})"
        rf"(?!\s*%)",
        re.IGNORECASE,
    )

    for row in rows:
        row_text = " ".join(
            item["text"] for item in row
        )

        match = pattern.search(row_text)

        if not match:
            continue

        amount = parse_amount(match.group(1))

        if amount is not None:
            return amount

    return None

def extract_discount(
    rows: list[list[dict]],
    merchant_name: str | None = None,
) -> int | None:
    profile = get_merchant_profile(merchant_name)

    labels = profile.get(
        "discount_labels",
        ["DISKON", "POTONGAN"],
    )

    return extract_labeled_amount(rows, labels)


def extract_tax(
    rows: list[list[dict]],
    merchant_name: str | None = None,
) -> int | None:
    profile = get_merchant_profile(merchant_name)

    labels = profile.get(
        "tax_labels",
        ["PPN", "PAJAK"],
    )

    return extract_labeled_amount(rows, labels)


def extract_service_charge(
    rows: list[list[dict]],
    merchant_name: str | None = None,
) -> int | None:
    profile = get_merchant_profile(merchant_name)

    labels = profile.get(
        "service_charge_labels",
        ["SERVICE CHARGE", "BIAYA LAYANAN"],
    )

    return extract_labeled_amount(rows, labels)

def extract_financial_components(
    rows: list[list[dict]],
    merchant_name: str | None = None,
) -> dict:
    discount = extract_discount(rows, merchant_name)
    tax = extract_tax(rows, merchant_name)
    service_charge = extract_service_charge(
        rows,
        merchant_name,
    )

    return {
        "discount": discount,
        "tax": tax,
        "service_charge": service_charge,
    }

def validate_financial_components(components: dict) -> dict:
    missing_components = [
        name
        for name, value in components.items()
        if value is None
    ]

    if missing_components:
        return {
            "status": "INCOMPLETE",
            "missing_components": missing_components,
            "message": "Ada komponen finansial yang belum ditemukan",
        }

    return {
        "status": "COMPLETE",
        "missing_components": [],
        "message": "Seluruh komponen finansial berhasil diekstrak",
    }

def get_merchant_profile(merchant_name: str | None) -> dict:
    if merchant_name is None:
        return {}

    return MERCHANT_PROFILES.get(merchant_name, {})

if __name__ == "__main__":
    sample_rows = [
        # 1. Merchant signature
        [
            {
                "text": "FRESH CENGGER AYAM NO 36",
                "confidence": 0.9998,
                "box": [200, 263, 509, 302],
            },
        ],
        [
            {
                "text": "KONTAK@INDOMARET.CO.ID",
                "confidence": 0.9940,
                "box": [220, 1107, 594, 1147],
            },
        ],
        [
            {
                "text": "KLIKINDOMARET",
                "confidence": 1.0000,
                "box": [292, 1146, 533, 1184],
            },
        ],

        # 2. Transaction date
        [
            {
                "text": "21.10.26-13:36/4.5.3/TIXS-49701/YUANI/04",
                "confidence": 0.9863,
                "box": [121, 425, 626, 477],
            },
        ],

        # 3. Item
        [
            {
                "text": "HMLYN BTRSCTCH LT",
                "confidence": 0.9988,
                "box": [133, 561, 367, 597],
            },
            {
                "text": "1",
                "confidence": 0.9997,
                "box": [407, 558, 455, 595],
            },
            {
                "text": "25000",
                "confidence": 1.0000,
                "box": [444, 557, 516, 594],
            },
            {
                "text": "25,000",
                "confidence": 1.0000,
                "box": [559, 554, 641, 592],
            },
        ],

        # 4. Total belanja
        [
            {
                "text": "TOTAL BELANJA :",
                "confidence": 0.9938,
                "box": [327, 641, 513, 676],
            },
            {
                "text": "25,000",
                "confidence": 1.0000,
                "box": [560, 636, 642, 674],
            },
        ],

        # 5. Payment information
        [
            {
                "text": "NON TUNAI :",
                "confidence": 0.9770,
                "box": [379, 722, 513, 754],
            },
            {
                "text": "25,000",
                "confidence": 1.0000,
                "box": [560, 717, 643, 754],
            },
        ],
    ]

    receipt = parse_receipt(sample_rows)

    print("Extracted receipt:")
    print(receipt)

    print("\nExtracted items:")
    for item in receipt["items"]:
        print(item)

    print("\nTesting receipt total validation:")

    test_items = [
        {
            "name": "Item A",
            "subtotal": 7000,
        },
        {
            "name": "Item B",
            "subtotal": 4000,
        },
        {
            "name": "Item C",
            "subtotal": 5000,
        },
    ]

    # Test 1: Total cocok
    print(
        "Test 1:",
        validate_receipt_total(test_items, 16000)
    )

    # Test 2: Total berbeda
    print(
        "Test 2:",
        validate_receipt_total(test_items, 15000)
    )

    # Test 3: Total tidak ditemukan
    print(
        "Test 3:",
        validate_receipt_total(test_items, None)
    )

    # Test 4: Ada item tanpa subtotal
    incomplete_items = [
        {"name": "Item A", "subtotal": 7000},
        {"name": "Item B", "subtotal": None},
    ]

    print(
        "Test 4:",
        validate_receipt_total(incomplete_items, 7000)
    )
