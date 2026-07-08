import ctypes
import ctypes.wintypes
import time

from PySide6.QtCore import Qt, QTimer, QPoint, QRect, QAbstractNativeEventFilter
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QWidget

from ui.reminder_window import ReminderPanel

from core.constants import FRAME_INTERVAL_MS
from core.layout import CatLayout

WM_POWERBROADCAST = 0x0218
PBT_APMSUSPEND = 0x0004
PBT_APMRESUMESUSPEND = 0x0007
PBT_APMRESUMEAUTOMATIC = 0x0012


class PowerEventFilter(QAbstractNativeEventFilter):
    """Handle system sleep/wake events."""

    def __init__(self, on_suspend, on_resume):
        super().__init__()
        self._on_suspend = on_suspend
        self._on_resume = on_resume

    def nativeEventFilter(self, event_type, message):
        if event_type == "windows_generic_MSG":
            msg = ctypes.wintypes.MSG.from_address(int(message))
            if msg.message == WM_POWERBROADCAST:
                if msg.wParam == PBT_APMSUSPEND:
                    self._on_suspend()
                elif msg.wParam in (PBT_APMRESUMESUSPEND, PBT_APMRESUMEAUTOMATIC):
                    self._on_resume()
        return False, 0


class CatWindow(QWidget):
    """Passive renderer window. Only reads state and draws."""

    BOTTOM_MARGIN = 8

    def __init__(self, cat, input_thread, settings, sleep_behavior):
        super().__init__()
        self.cat = cat
        self.input_thread = input_thread
        self.settings = settings
        self.sleep_behavior = sleep_behavior

        self._last_frame_time = None
        self._drag_start = None
        self.reminder_panel = ReminderPanel(self)
        self.reminder_panel.hide()

        # Body width in pixels drives the whole composite size.
        self._body_w = int(64 * settings.scale)

        self._setup_window()
        self._setup_render_loop()

    def _setup_window(self) -> None:
        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
        )
        # self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_NoSystemBackground)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setMouseTracking(True)

        # Cat composite is ~0.95x body width tall; leave headroom for
        # stretch animation and smoke particles.
        width = 520
        height = 700

        self.resize(width, height)
        self.move(self.settings.pos_x, self.settings.pos_y)
        self.setWindowOpacity(self.settings.opacity)

    def _setup_render_loop(self) -> None:
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(FRAME_INTERVAL_MS)

    def _tick(self) -> None:
        """Frame tick: feed input, update cat state, redraw if dirty."""
        now = time.monotonic()
        dt = (now - self._last_frame_time) if self._last_frame_time else (1.0 / 30.0)
        self._last_frame_time = now

        events = self.input_thread.drain_events()
        self.cat.state.window_x = self.x()
        self.cat.state.window_y = self.y()

        local_cursor = self.mapFromGlobal(self.cursor().pos())
        self.cat.state.is_hovered = self.rect().contains(local_cursor)

        if self.cat.update(dt, events):
            self.update()

    # ===== RENDERING (read-only on state) =====

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, False)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, False)

        state = self.cat.state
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
            painter.end()
            return

        # Body anchored bottom-center; scroll stretch changes its height.
        stretch = int(state.stretch_offset * 0.12)
        body_h = max(1, body.height() + stretch)
        body_x = (self.width() - self._body_w) // 2
        body_y = self.height() - body_h - 20
        painter.drawPixmap(QRect(body_x, body_y, self._body_w, body_h), body)

        # Head rides on the body top.
        head_name = f"head_{self._head_state(state)}"
        head_w = int(self._body_w * anchor.head_width)
        head = loader.get(head_name, head_w)
        if not head.isNull():
            head_h = head.height()
            head_x = body_x + int(self._body_w * anchor.head_cx) - head_w // 2
            head_y = body_y - head_h + int(head_h * anchor.head_overlap)
            painter.drawPixmap(QRect(head_x, head_y, head_w, head_h), head)

        # Draw paws with animation offset while typing
        # self._draw_paws(painter, body_x, body_y, state)

        # Draw particles (hearts only)
        self._draw_particles(painter, body_x + self._body_w // 2, body_y)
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

    def open_reminder(self):
        print("OPEN")
        if self.reminder_panel.isVisible():
            self.reminder_panel.hide()
            self.cat.state.reminder_open = False
            self.update()
            return

        panel_w = self.reminder_panel.width()
        panel_h = self.reminder_panel.height()

        x = (self.width() - panel_w) // 2
        y = 20

        self.reminder_panel.move(x, y)

        print(self.reminder_panel.geometry())

        self.cat.state.reminder_open = True

        self.reminder_panel.show()
        self.reminder_panel.repaint()
        self.reminder_panel.raise_()

        self.update()
        
    def close_reminder(self):
        if self.reminder_window:
            self.reminder_window.hide()

        self.cat.state.reminder_open = False
        self.cat.state.dirty = True
        
    def position_reminder(self):
        if self.reminder_window is None:
            return

        panel_w = self.reminder_window.width()
        panel_h = self.reminder_window.height()

        cat_x = self.x()
        cat_y = self.y()

        screen = self.screen().availableGeometry()

        # coba tampil di atas dulu
        new_x = cat_x + (self.width() - panel_w) // 2
        new_y = cat_y - panel_h - 10


        # kalau keluar layar atas
        if new_y < screen.top():
            new_y = cat_y + self.height() + 10


        self.reminder_window.move(
            new_x,
            new_y
        )

    # ===== WINDOW INTERACTION =====

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.open_reminder()
            
    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            self._drag_start = event.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, event) -> None:
        if self._drag_start is not None and event.buttons() == Qt.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_start)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.LeftButton and self._drag_start is not None:
            self._drag_start = None
            self.settings.pos_x = self.x()
            self.settings.pos_y = self.y()
            self.settings.save()

    def closeEvent(self, event) -> None:
        self.settings.pos_x = self.x()
        self.settings.pos_y = self.y()
        self.settings.save()
        self.input_thread.stop()
        event.accept()
