import random
from behavior.base import Behavior


class BlinkBehavior(Behavior):
    """The only automatic idle animation. Eyes blink periodically."""

    def __init__(self):
        self._timer = 0.0
        self._next_blink = random.uniform(2.5, 6.0)
        self._blink_duration = 0.12
        self._blinking = False
        self._blink_timer = 0.0

    def update(self, cat, dt: float) -> None:
        if cat.state.eyes_closed or cat.state.sleep_stage != "awake":
            cat.state.is_blinking = False
            return

        if self._blinking:
            self._blink_timer += dt
            if self._blink_timer >= self._blink_duration:
                self._blinking = False
                self._blink_timer = 0.0
                self._next_blink = random.uniform(2.5, 6.0)
                cat.state.is_blinking = False
                cat.state.dirty = True
            return

        self._timer += dt
        if self._timer >= self._next_blink:
            self._timer = 0.0
            self._blinking = True
            cat.state.is_blinking = True
            cat.state.dirty = True
