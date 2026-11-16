from pathlib import Path
import cv2
import matplotlib.pyplot as plt

# path config
INPUT_PATH = Path("samples/receipt.jpeg")
OUTPUT_DIR = Path("outputs")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# load image
image = cv2.imread(str(INPUT_PATH))

if image is None:
    raise FileNotFoundError(
        f"Image cannot be read: {INPUT_PATH}"
    )

print("Original image shape:", image.shape)
print("Original image dtype:", image.dtype)

# resize

height, width = image.shape[:2]

max_width = 1600

if width > max_width:
    scale = max_width / width

    new_width = int(width * scale)
    new_height = int(height * scale)

    resized = cv2.resize(
        image,
        (new_width, new_height),
        interpolation=cv2.INTER_AREA
    )
else:
    resized = image.copy()

print("Resized image shape:", resized.shape)

# grayscale
gray = cv2.cvtColor(
    resized,
    cv2.COLOR_BGR2GRAY
)

# gaussian blur
blurred = cv2.GaussianBlur(
    gray,
    (3,3),
    0
)

# global threshold
_, binary = cv2.threshold(
    blurred,
    150,
    255,
    cv2.THRESH_BINARY
)

# adaptive threshold
adaptive = cv2.adaptiveThreshold(
    blurred,
    255,
    cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
    cv2.THRESH_BINARY,
    31,
    10
)

# morphological opening
kernel = cv2.getStructuringElement(
    cv2.MORPH_RECT,
    (2,2)
)

opening = cv2.morphologyEx(
    adaptive, 
    cv2.MORPH_OPEN,
    kernel
)

# save outputs
cv2.imwrite(str(OUTPUT_DIR / "resized.jpg"), resized)
cv2.imwrite(str(OUTPUT_DIR / "grayscale.jpg"), gray)
cv2.imwrite(str(OUTPUT_DIR / "blurred.jpg"), blurred)
cv2.imwrite(str(OUTPUT_DIR / "binary.jpg"), binary)
cv2.imwrite(str(OUTPUT_DIR / "adaptive.jpg"), adaptive)
cv2.imwrite(str(OUTPUT_DIR / "opening.jpg"), opening)

# visualize comparison
original_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

images = [
    ("Original", original_rgb),
    ("Grayscale", gray),
    ("Gaussian Blur", blurred),
    ("Global Threshold", binary),
    ("Adaptive Threshold", adaptive),
    ("Morphological Opening", opening),
]

fig, axes = plt.subplots(2,3, figsize=(15,10))

for ax, (title, img) in zip(axes.flat, images):
    ax.imshow(img, cmap="gray" if len(img.shape) == 2 else None)
    ax.set_title(title)
    ax.axis("off")

plt.tight_layout()
plt.show()

print("Preprocessing completed")