
from pathlib import Path

from paddleocr import PaddleOCR


# Lokasi gambar struk
IMAGE_PATH = Path("outputs") / "opening.jpg"

# Folder untuk menyimpan hasil OCR
OUTPUT_DIR = Path("outputs/ocr")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def main():
    if not IMAGE_PATH.exists():
        raise FileNotFoundError(
            f"Receipt image not found: {IMAGE_PATH}"
        )

    # Inisialisasi OCR pipeline
    ocr = PaddleOCR(
        lang="en",
        use_doc_orientation_classify=False,
        use_doc_unwarping=False,
        use_textline_orientation=False,
    )

    # Jalankan inference
    results = ocr.predict(str(IMAGE_PATH))

    # Tampilkan hasil setiap halaman/gambar
    for index, result in enumerate(results):
        texts = result["rec_texts"]
        scores = result["rec_scores"]
        boxes = result["rec_boxes"]

        print(f"\n===== OCR RESULT {index + 1} =====")

        for text, score, box in zip(texts, scores, boxes):
            print(
                f"Text: {text:<35} "
                f"Confidence: {score:.4f} "
                f"Box: {box.tolist()}"
            )

        # Simpan hasil terstruktur dan gambar visualisasi
        result.save_to_json(str(OUTPUT_DIR))
        result.save_to_img(str(OUTPUT_DIR))

    print(f"\nResults saved in: {OUTPUT_DIR.resolve()}")


if __name__ == "__main__":
    main()
