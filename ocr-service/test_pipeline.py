from pprint import pprint

from receipt_pipeline import process_receipt


if __name__ == "__main__":
    image_path = "samples/receipt.jpeg"

    result = process_receipt(image_path)

    print("========== RECEIPT PIPELINE RESULT ==========")
    pprint(result, sort_dicts=False)