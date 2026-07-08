from PySide6.QtCore import Qt, QPoint, QRect
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QWidget

from core.layout import CatLayout


class CatCanvas(QWidget):
    """Passive renderer. Paints only the cat sprite/particles — no input,
    no drag, no reminder logic. Mouse events pass through to the parent
    (DeskCatRoot) so dragging/double-click keep working unchanged."""

    def __init__(self, cat, body_w: int, parent=None):
        super().__init__(parent)
        self.cat = cat
        self._body_w = body_w
        self.setAttribute(Qt.WA_TransparentForMouseEvents)

    def _layout(self, state):
        """Compute the body/head pixmaps and their local rects.

        Shared by paintEvent and sprite_rect() so hit-testing/positioning
        code never drifts out of sync with what's actually drawn.
        """
        loader = self.cat.sprite_loader

        body_name = (
            "body_typing"
            if state.typing_timer > 0
            else "body_neutral"
        )

        # Use BURNT anchor only for explosion state, NEUTRAL for all others
        if state.heat_state == "explosion":
            anchor = CatLayout.BURNT
        else:
            anchor = CatLayout.NEUTRAL

        body = loader.get(body_name, self._body_w)
        if body.isNull():
            return None

        # Body anchored bottom-center; scroll stretch changes its height.
        stretch = int(state.stretch_offset * 0.12)
        body_h = max(1, body.height() + stretch)
        body_x = (self.width() - self._body_w) // 2
        body_y = self.height() - body_h - 20
        body_rect = QRect(body_x, body_y, self._body_w, body_h)

        head_name = f"head_{self._head_state(state)}"
        head_w = int(self._body_w * anchor.head_width)
        head = loader.get(head_name, head_w)
        head_rect = None
        if not head.isNull():
            head_h = head.height()
            head_x = body_x + int(self._body_w * anchor.head_cx) - head_w // 2
            head_y = body_y - head_h + int(head_h * anchor.head_overlap)
            head_rect = QRect(head_x, head_y, head_w, head_h)

        return {
            "body": body,
            "body_rect": body_rect,
            "head": head,
            "head_rect": head_rect,
        }

    def sprite_rect(self) -> QRect:
        """Local bounding rect of the actual visible cat sprite (body +
        head), as opposed to this widget's full oversized canvas rect."""
        layout = self._layout(self.cat.state)
        if layout is None:
            return QRect(0, 0, 0, 0)

        rect = layout["body_rect"]
        if layout["head_rect"] is not None:
            rect = rect.united(layout["head_rect"])
        return rect

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, False)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, False)

        # Clear the previous frame first. Without this, semi-transparent
        # sprite edges (e.g. the collar) never get wiped under the
        # translucent top-level window and visually accumulate frame
        # over frame instead of being replaced.
        painter.setCompositionMode(QPainter.CompositionMode_Source)
        painter.fillRect(self.rect(), Qt.transparent)
        painter.setCompositionMode(QPainter.CompositionMode_SourceOver)

        state = self.cat.state
        layout = self._layout(state)
        if layout is None:
            painter.end()
            return

        body_rect = layout["body_rect"]
        painter.drawPixmap(body_rect, layout["body"])

        if layout["head_rect"] is not None:
            painter.drawPixmap(layout["head_rect"], layout["head"])

        # Draw paws with animation offset while typing
        # self._draw_paws(painter, body_rect.x(), body_rect.y(), state)

        # Draw particles (hearts only)
        self._draw_particles(
            painter, body_rect.x() + self._body_w // 2, body_rect.y()
        )
        painter.end()

    @staticmethod
    def _head_state(state) -> str:
        """Pick head sprite variant from cat state."""
        if hasattr(state, "reminder_open") and state.reminder_open:
            return "happy"
        if state.reminder_open:
            return "happy"
        if state.heat_state == "explosion":
            return "burnt"
        if state.sleep_stage in ("sleeping", "deep_sleep"):
            return "sleepy"
        if state.heat_state in ("fire", "very_red"):
            return "angry"
        if state.eyes_closed or state.is_blinking:
            return "happy"
        return "normal"

    def _draw_paws(self, painter, body_x: int, body_y: int, state) -> None:
        """Draw animated paws on top of body."""
        if (
            state.typing_timer <= 0
            and state.paw_left_offset == 0
            and state.paw_right_offset == 0
        ):
            return

        paw_left = self.cat.sprite_loader.get("paw_left", max(16, self._body_w // 3))
        if paw_left.isNull():
            return

        paw_w = paw_left.width()
        paw_h = paw_left.height()

        # Position paws in lower-middle area of body with animation offset
        body_h = int(self._body_w * 0.95)
        paw_base_y = body_y + int(body_h * 0.65)

        # Left paw - offset on left side, moves up-down while typing
        paw_left_y = paw_base_y - int(state.paw_left_offset)
        paw_left_x = body_x + max(2, self._body_w // 5)
        painter.drawPixmap(QPoint(paw_left_x, paw_left_y), paw_left)

        # Right paw - flipped version of left paw, offset on right side
        paw_right_y = paw_base_y - int(state.paw_right_offset)
        paw_right_x = body_x + self._body_w - paw_w - max(2, self._body_w // 5)

        painter.save()
        painter.translate(paw_right_x + paw_w // 2, paw_right_y + paw_h // 2)
        painter.scale(-1, 1)
        painter.translate(-paw_w // 2, -paw_h // 2)
        painter.drawPixmap(QPoint(0, 0), paw_left)
        painter.restore()

    def _draw_particles(self, painter, cx: int, top_y: int) -> None:
        """Draw heart particles only."""
        heart = self.cat.sprite_loader.get("heart", max(8, self._body_w // 4))

        for particle in self.cat.state.particles:
            # Only draw hearts, skip smoke
            if particle.get("type") != "heart":
                continue

            life = particle["life"]
            age = particle["age"]
            alpha = max(0.0, 1.0 - age / life) if life > 0 else 0.0

            if heart.isNull():
                continue

            painter.setOpacity(alpha)
            x = int(cx + particle["x"] - heart.width() // 2)
            y = int(top_y + particle["y"] - heart.height() // 2)
            painter.drawPixmap(QPoint(x, y), heart)

        painter.setOpacity(1.0)
