import queue
import threading
from pynput import mouse, keyboard
from core.constants import HEAT_INCREASE_PER_KEY


class InputThread:
    """Runs pynput listeners on a background thread. Never touches Qt widgets directly."""

    def __init__(self):
        self.event_queue: queue.Queue = queue.Queue()
        self._mouse_listener = None
        self._keyboard_listener = None

    def start(self) -> None:
        self._mouse_listener = mouse.Listener(
            on_move=self._on_move,
            on_scroll=self._on_scroll,
        )
        self._keyboard_listener = keyboard.Listener(
            on_press=self._on_key_press,
        )
        self._mouse_listener.start()
        self._keyboard_listener.start()

    def stop(self) -> None:
        if self._mouse_listener:
            self._mouse_listener.stop()
        if self._keyboard_listener:
            self._keyboard_listener.stop()

    def _on_move(self, x, y) -> None:
        self.event_queue.put({"type": "mouse_move", "x": x, "y": y})

    def _on_scroll(self, x, y, dx, dy) -> None:
        self.event_queue.put({"type": "scroll", "delta": dy})

    def _on_key_press(self, key) -> None:
        self.event_queue.put({"type": "key", "amount": HEAT_INCREASE_PER_KEY})

    def drain_events(self) -> list:
        events = []
        while True:
            try:
                events.append(self.event_queue.get_nowait())
            except queue.Empty:
                break
        return events
