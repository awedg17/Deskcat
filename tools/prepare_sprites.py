"""Build tool: clean raw AI-exported sprites into render-ready assets.

Raw exports in assets/sprites/ contain a baked-in semi-transparent
vignette halo and huge empty margins. This tool:

1. Removes the halo (pixels below the alpha threshold become fully transparent)
2. Crops each sprite to its visible content
3. Saves flat, render-ready files into assets/processed/

Run once after adding or changing raw sprites:

    python tools/prepare_sprites.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtCore import QRect
from PySide6.QtGui import QGuiApplication, QImage

RAW_DIR = os.path.join("assets", "sprites")
OUT_DIR = os.path.join("assets", "processed")

# Pixel-art content is essentially opaque; the halo is a soft gradient.
ALPHA_THRESHOLD = 128

# Sprites the renderer actually uses. Everything else is skipped on purpose:
# eyes/mouth/tail overlays do not align with the baked-in head features.
USED_SPRITES = [
    ("body/body_neutral.png", "body_neutral.png"),
    ("body/body_typing.png", "body_typing.png"),
    ("head/head_normal.png", "head_normal.png"),
    ("head/head_happy.png", "head_happy.png"),
    ("head/head_sleepy.png", "head_sleepy.png"),
    ("head/head_angry.png", "head_angry.png"),
    ("head/head_burnt.png", "head_burnt.png"),
    ("effects/smoke.png", "smoke.png"),
    ("effects/burn_overlay.png", "burn_overlay.png"),
]


def clean_and_crop(path: str) -> QImage:
    """Strip halo pixels and crop to visible content."""
    img = QImage(path).convertToFormat(QImage.Format_ARGB32)

    minx, miny = img.width(), img.height()
    maxx, maxy = -1, -1

    for y in range(img.height()):
        for x in range(img.width()):
            color = img.pixelColor(x, y)
            if color.alpha() < ALPHA_THRESHOLD:
                color.setAlpha(0)
                img.setPixelColor(x, y, color)
            else:
                minx = min(minx, x)
                maxx = max(maxx, x)
                miny = min(miny, y)
                maxy = max(maxy, y)

    if maxx < 0:
        raise ValueError(f"{path} has no visible content")

    return img.copy(QRect(minx, miny, maxx - minx + 1, maxy - miny + 1))


def main() -> None:
    app = QGuiApplication(sys.argv)

    os.makedirs(OUT_DIR, exist_ok=True)

    for raw_rel, out_name in USED_SPRITES:
        raw_path = os.path.join(RAW_DIR, raw_rel)
        if not os.path.exists(raw_path):
            print(f"SKIP (missing): {raw_rel}")
            continue

        cleaned = clean_and_crop(raw_path)
        out_path = os.path.join(OUT_DIR, out_name)
        cleaned.save(out_path)
        print(f"{raw_rel} -> {out_name} ({cleaned.width()}x{cleaned.height()})")


if __name__ == "__main__":
    main()
