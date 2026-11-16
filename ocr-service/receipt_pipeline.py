from ocr_engine import run_ocr
from layout_analysis import (
    convert_ocr_result,
    group_texts_into_rows,
)
from receipt_parser import parse_receipt


def process_receipt(image_path: str) -> dict:
    # Step 1: Run OCR
    ocr_results = run_ocr(image_path)

    extracted_pages = []

    # Step 2: Process each OCR page
    for result in ocr_results:
        # Convert PaddleOCR result into our own data structure
        ocr_elements = convert_ocr_result(result)

        # Group text elements into rows
        rows = group_texts_into_rows(ocr_elements)

        # Step 3: Parse receipt information
        receipt_data = parse_receipt(rows)

        extracted_pages.append(receipt_data)

    return {
        "pages": extracted_pages,
    }