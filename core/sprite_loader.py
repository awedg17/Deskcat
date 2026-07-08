import os
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap


class SpriteLoader:
    """Load render-ready sprites from assets/processed/ and cache scaled copies.

    Sprites must be prepared first with tools/prepare_sprites.py.
    """

    def __init__(self, processed_dir: str):
        self.processed_dir = processed_dir
        self._cache: dict = {}

    def get(self, name: str, width: int) -> QPixmap:
        """Get sprite scaled to the given width. Returns null pixmap if missing."""
        key = (name, width)
        if key in self._cache:
            return self._cache[key]

        path = os.path.join(self.processed_dir, f"{name}.png")
        pixmap = QPixmap(path) if os.path.exists(path) else QPixmap()

        if not pixmap.isNull():
            pixmap = pixmap.scaledToWidth(width, Qt.FastTransformation)

        self._cache[key] = pixmap
        return pixmap
