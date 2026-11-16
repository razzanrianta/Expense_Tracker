from statistics import median
def get_center(box):
    x_min, y_min, x_max, y_max = box

    center_x = (x_min + x_max) / 2
    center_y = (y_min + y_max) / 2

    return center_x, center_y

def get_x_center(box: list) -> float:
    x_min, _, x_max, _ = box
    return (x_min + x_max) / 2

def get_y_center(box: list) -> float:
    _, y_min, _, y_max = box
    return (y_min + y_max) / 2

def get_box_width(box: list) -> float:
    x_min, _, x_max, _ = box
    return x_max - x_min

def get_box_height(box: list) -> float:
    _, y_min, _, y_max = box
    return y_max - y_min

def group_texts_into_rows(
    elements: list[dict],
    overlap_threshold: float = 0.5,
) -> list[list[dict]]:
    if not elements:
        return []

    tolerance = calculate_row_tolerance(elements)

    sorted_elements = sorted(
        elements,
        key=lambda item: get_y_center(item["box"]),
    )

    rows = []

    for element in sorted_elements:
        element_y = get_y_center(element["box"])

        matched_candidates = []

        for row in rows:
            row_center_y = median(
                get_y_center(item["box"])
                for item in row
            )

            center_distance = abs(
                element_y - row_center_y
            )

            overlap = max(
                get_vertical_overlap_ratio(
                    element["box"],
                    existing["box"],
                )
                for existing in row
            )

            if (
                overlap >= overlap_threshold
                or center_distance <= tolerance
            ):
                matched_candidates.append(
                    (
                        overlap >= overlap_threshold,
                        overlap,
                        -center_distance,
                        row,
                    )
                )

        if matched_candidates:
            matched_row = max(
                matched_candidates,
                key=lambda candidate: candidate[:3],
            )[3]

            matched_row.append(element)
        else:
            rows.append([element])

    for row in rows:
        row.sort(
            key=lambda item: get_x_center(item["box"])
        )

    return rows

def convert_ocr_result(result):
    texts = result["rec_texts"]
    scores = result["rec_scores"]
    boxes = result["rec_boxes"]

    elements = []

    for text, score, box in zip(texts, scores, boxes):
        elements.append({
            "text": str(text),
            "confidence": float(score),
            "box": box.tolist() if hasattr(box, "tolist") else list(box),
        })

    return elements

def get_normalized_x_center(
    box: list,
    image_width: int,
) -> float:
    if image_width <= 0:
        raise ValueError("image_width must be positive")

    x_min, _, x_max, _ = box

    center_x = (x_min + x_max) / 2

    return center_x / image_width

def calculate_row_tolerance(
    elements: list[dict],
    height_ratio: float = 0.75,
) -> float:
    if not elements:
        return 0.0

    heights = [
        get_box_height(item["box"])
        for item in elements
        if get_box_height(item["box"]) > 0
    ]

    if not heights:
        return 0.0

    typical_height = median(heights)

    return typical_height * height_ratio

def get_vertical_overlap_ratio(
    box_a: list,
    box_b: list,
) -> float:
    _, a_top, _, a_bottom = box_a
    _, b_top, _, b_bottom = box_b

    height_a = a_bottom - a_top
    height_b = b_bottom - b_top

    if height_a <= 0 or height_b <= 0:
        return 0.0

    overlap = max(
        0,
        min(a_bottom, b_bottom) - max(a_top, b_top),
    )

    return overlap / min(height_a, height_b)

def get_vertical_gap(
    box_a: list,
    box_b: list,
) -> float:
    _, a_top, _, a_bottom = box_a
    _, b_top, _, b_bottom = box_b

    if a_bottom < b_top:
        return b_top - a_bottom

    if b_bottom < a_top:
        return a_top - b_bottom

    return 0.0

def get_row_bounds(row: list[dict]) -> list[float]:
    boxes = [
        item["box"]
        for item in row
    ]

    return [
        min(box[0] for box in boxes),
        min(box[1] for box in boxes),
        max(box[2] for box in boxes),
        max(box[3] for box in boxes),
    ]

def get_row_vertical_gap(
    row_a: list[dict],
    row_b: list[dict],
) -> float:
    bounds_a = get_row_bounds(row_a)
    bounds_b = get_row_bounds(row_b)

    return get_vertical_gap(bounds_a, bounds_b)

def group_rows_into_blocks(
    rows: list[list[dict]],
    gap_ratio: float = 1.5,
) -> list[list[list[dict]]]:
    if not rows:
        return []

    all_elements = [
        item
        for row in rows
        for item in row
    ]

    typical_height = median(
        get_box_height(item["box"])
        for item in all_elements
        if get_box_height(item["box"]) > 0
    )

    if typical_height == 0:
        return [[row] for row in rows]

    max_gap = typical_height * gap_ratio

    blocks = [[rows[0]]]

    for current_row in rows[1:]:
        previous_row = blocks[-1][-1]

        vertical_gap = get_row_vertical_gap(
            previous_row,
            current_row,
        )

        if vertical_gap <= max_gap:
            blocks[-1].append(current_row)
        else:
            blocks.append([current_row])

    return blocks

if __name__ == "__main__":
    texts = [
        "HMLYN BTRSCTCH LT",
        "1 25000",
        "25,000",
        "TOTAL BELANJA :",
        "25,000",
    ]

    boxes = [
        [147, 560, 372, 600],
        [404, 557, 518, 597],
        [558, 554, 643, 595],
        [326, 639, 515, 680],
        [559, 636, 643, 676],
    ]

    rows = group_texts_into_rows(texts, boxes)

    for index, row in enumerate(rows, start=1):
        print(f"\nROW {index}")

        for item in row:
            print(f"  {item['text']}")
