import ctypes
import ctypes.wintypes
import time

from PySide6.QtCore import Qt, QTimer, QAbstractNativeEventFilter
from PySide6.QtWidgets import QWidget

from ui.reminder_window import ReminderPanel
from ui.notification_bubble import NotificationBubble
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
        self.reminder_panel.close_requested.connect(self.close_reminder)
        self.reminder_panel.task_added.connect(self._show_task_notification)

        self.notification_bubble = NotificationBubble(self)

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
        self.setAttribute(Qt.WA_TranslucentBackground)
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
        if self.reminder_panel.isVisible():
            self.close_reminder()
            return

        self.position_reminder()

        self.cat.state.reminder_open = True

        self.reminder_panel.show_animated()

        self.canvas.update()

    def close_reminder(self):
        self.reminder_panel.hide_animated()

        self.cat.state.reminder_open = False
        self.cat.state.dirty = True
        self.canvas.update()

    def _show_task_notification(self, title: str, date: str):
        bubble = self.notification_bubble
        bubble.set_text(f"{date}  ·  {title}")
        self._position_above_anchor(bubble)
        bubble.reveal()

    def _position_above_anchor(self, widget) -> None:
        """Position widget (a bubble/toast) above whichever is currently
        the topmost DeskCat element: the reminder panel if it's open,
        otherwise the cat sprite itself. Same above-only-with-fallback
        rule as position_reminder, just anchored differently."""
        w = widget.width()
        h = widget.height()

        if self.reminder_panel.isVisible():
            anchor_x = self.reminder_panel.x()
            anchor_y = self.reminder_panel.y()
            anchor_w = self.reminder_panel.width()
        else:
            sprite_local = self.canvas.sprite_rect()
            anchor_x = self.x() + sprite_local.x()
            anchor_y = self.y() + sprite_local.y()
            anchor_w = sprite_local.width()

        screen = self.screen().availableGeometry()
        space_above = anchor_y - screen.top()

        if space_above >= h + self.REMINDER_GAP:
            new_y = anchor_y - h - self.REMINDER_GAP
        else:
            new_y = anchor_y + self.REMINDER_GAP

        new_x = anchor_x + (anchor_w - w) // 2

        new_x = max(screen.left(), min(new_x, screen.right() - w))
        new_y = max(screen.top(), min(new_y, screen.bottom() - h))

        widget.move(new_x, new_y)

    REMINDER_GAP = 8

    def position_reminder(self):
        panel_w = self.reminder_panel.width()
        panel_h = self.reminder_panel.height()

        # Anchor on the actual visible cat sprite, not this window's
        # oversized 520x700 bounding box (which has empty headroom above
        # the cat for animations) — otherwise "above/below the cat" is
        # measured against the wrong rectangle and the panel can end up
        # overlapping the sprite or drifting from the real screen edges.
        sprite_local = self.canvas.sprite_rect()
        sprite_x = self.x() + sprite_local.x()
        sprite_y = self.y() + sprite_local.y()
        sprite_w = sprite_local.width()
        sprite_h = sprite_local.height()
        sprite_bottom = sprite_y + sprite_h

        screen = self.screen().availableGeometry()
        space_above = sprite_y - screen.top()

        # Always prefer above the cat; only drop below when the panel
        # genuinely doesn't fit above, never based on which side has
        # more room.
        if space_above >= panel_h + self.REMINDER_GAP:
            new_y = sprite_y - panel_h - self.REMINDER_GAP
        else:
            new_y = sprite_bottom + self.REMINDER_GAP

        new_x = sprite_x + (sprite_w - panel_w) // 2

        # Clamp so the panel never lands partially off-screen.
        new_x = max(screen.left(), min(new_x, screen.right() - panel_w))
        new_y = max(screen.top(), min(new_y, screen.bottom() - panel_h))

        self.reminder_panel.move(new_x, new_y)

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
            if self.reminder_panel.isVisible():
                self.position_reminder()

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
