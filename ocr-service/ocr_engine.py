from paddleocr import PaddleOCR


# Inisialisasi model satu kali ketika modul pertama kali dimuat.
ocr = PaddleOCR(
    lang="en",
    use_doc_orientation_classify=False,
    use_doc_unwarping=False,
    use_textline_orientation=False,
)


def run_ocr(image_path: str):
    results = ocr.predict(input=image_path)

    return results