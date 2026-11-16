from pathlib import Path
from paddleocr import PaddleOCR
from layout_analysis import (
    convert_ocr_result,
    group_texts_into_rows,
    get_y_center,
    get_x_center,
    get_box_width,
    group_rows_into_blocks
)


IMAGE_PATH = Path("samples/receipt.jpeg")

def main():
    ocr = PaddleOCR(
        lang="en",
        use_doc_orientation_classify=False,
        use_doc_unwarping=False,
        use_textline_orientation=False,
    )

    results = ocr.predict(str(IMAGE_PATH))

    for page_number, result in enumerate(results, start=1):
        ocr_elements = convert_ocr_result(result)

        rows = group_texts_into_rows(
            ocr_elements,
            overlap_threshold=0.5,
        )

        print(f"\n========== PAGE {page_number} ==========")

        for row_number, row in enumerate(rows, start=1):
            print(f"\nROW {row_number}")

            for item in row:
                print(
                    f"  {item['text']:<35}"
                    f" x={get_x_center(item['box']):.1f}"
                    f" y={get_y_center(item['box']):.1f}"
                    f" width={get_box_width(item['box']):.1f}"
                )

        blocks = group_rows_into_blocks(rows)

        print("\n========== CONTENT BLOCKS ==========")

        for block_index, block in enumerate(blocks, start=1):
            print(f"\nBLOCK {block_index}")

            for row in block:
                row_text = " | ".join(
                    item["text"]
                    for item in row
                )

                print(f"  {row_text}")


if __name__ == "__main__":
    main()
