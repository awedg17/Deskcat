import ctypes
import ctypes.wintypes
import time

from PySide6.QtCore import Qt, QTimer, QAbstractNativeEventFilter
from PySide6.QtWidgets import QWidget

from ui.reminder_window import ReminderPanel
from render.canvas import CatCanvas

from core.constants import FRAME_INTERVAL_MS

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

        self.canvas = CatCanvas(self.cat, self._body_w, parent=self)
        self.canvas.setGeometry(self.rect())
        self.canvas.lower()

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
            self.canvas.update()

    # ===== WINDOW CHROME / REMINDER PANEL =====

    def open_reminder(self):
        print("OPEN")
        if self.reminder_panel.isVisible():
            self.reminder_panel.hide()
            self.cat.state.reminder_open = False
            self.canvas.update()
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

        self.canvas.update()
        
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
