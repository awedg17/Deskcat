from PySide6.QtCore import Qt, QTimer, QRectF, QPropertyAnimation, QEasingCurve, Property
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QHBoxLayout,
)


class _BubbleCard(QWidget):
    """Rounded surface for the toast, painted directly (no graphics effects)."""

    BACKGROUND_COLOR = QColor("#3a2c1f")
    BORDER_COLOR = QColor("#5c4830")
    CORNER_RADIUS = 12
    SHADOW_BLUR = 12
    SHADOW_OFFSET = 3

    def __init__(self, parent=None):
        super().__init__(parent)
        self._opacity = 1.0

    def set_opacity(self, value: float):
        self._opacity = max(0.0, min(1.0, value))
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)

        painter.setCompositionMode(QPainter.CompositionMode_Source)
        painter.fillRect(self.rect(), Qt.transparent)
        painter.setCompositionMode(QPainter.CompositionMode_SourceOver)

        painter.setOpacity(self._opacity)

        # Draw soft shadow manually.
        shadow_color = QColor(0, 0, 0, int(51 * self._opacity))
        for i in range(self.SHADOW_BLUR, 0, -2):
            alpha = int((51 / self.SHADOW_BLUR) * (self.SHADOW_BLUR - i))
            shadow_color.setAlpha(alpha)
            painter.setBrush(shadow_color)
            painter.setPen(Qt.NoPen)
            path = QPainterPath()
            path.addRoundedRect(
                QRectF(self.rect()).adjusted(
                    0.5 + i / 2,
                    0.5 + i / 2 + self.SHADOW_OFFSET,
                    -0.5 - i / 2,
                    -0.5 - i / 2 + self.SHADOW_OFFSET,
                ),
                self.CORNER_RADIUS,
                self.CORNER_RADIUS,
            )
            painter.drawPath(path)

        # Draw card body.
        path = QPainterPath()
        path.addRoundedRect(
            QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5),
            self.CORNER_RADIUS,
            self.CORNER_RADIUS,
        )

        painter.setPen(QPen(self.BORDER_COLOR, 1))
        painter.setBrush(self.BACKGROUND_COLOR)
        painter.drawPath(path)
        painter.end()


class NotificationBubble(QWidget):
    """Transient toast shown above the cat when a task is added.

    Not the Reminder Panel — no buttons, no interaction, auto-dismisses.
    """

    DISPLAY_MS = 2500
    FADE_IN_MS = 150
    FADE_OUT_MS = 300

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.Widget)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)

        self._opacity = 0.0
        self._dismiss_timer = QTimer(self)
        self._dismiss_timer.setSingleShot(True)
        self._dismiss_timer.timeout.connect(self._fade_out)
        self._anim = None

        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        self.card = _BubbleCard(self)
        outer.addWidget(self.card)

        card_layout = QHBoxLayout(self.card)
        card_layout.setContentsMargins(14, 8, 14, 8)

        self._label = QLabel("")
        self._label.setStyleSheet("color:#f6e7c8; font-size:12px;")
        card_layout.addWidget(self._label)

        self.hide()

    # ===== OPACITY PROPERTY =====

    def _get_opacity(self) -> float:
        return self._opacity

    def _set_opacity(self, value: float):
        self._opacity = max(0.0, min(1.0, value))
        self.card.set_opacity(self._opacity)
        self.update()

    opacity = Property(float, _get_opacity, _set_opacity)

    # ===== PUBLIC INTERFACE =====

    def set_text(self, text: str):
        """Update the label and resize to fit."""
        self._label.setText(text)
        self.adjustSize()

    def reveal(self):
        """Fade in at the current position and start auto-dismiss."""
        self._dismiss_timer.stop()
        self._opacity = 0.0
        self.card.set_opacity(0.0)
        self.show()
        self.raise_()

        self._animate_opacity(0.0, 1.0, self.FADE_IN_MS, on_finished=None)
        self._dismiss_timer.start(self.DISPLAY_MS)

    def _fade_out(self):
        self._animate_opacity(1.0, 0.0, self.FADE_OUT_MS, on_finished=self.hide)

    def _animate_opacity(self, start, end, duration_ms, on_finished):
        self._anim = QPropertyAnimation(self, b"opacity", self)
        self._anim.setDuration(duration_ms)
        self._anim.setStartValue(start)
        self._anim.setEndValue(end)
        self._anim.setEasingCurve(QEasingCurve.OutCubic if end > start else QEasingCurve.InCubic)
        if on_finished is not None:
            self._anim.finished.connect(on_finished)
        self._anim.start()
