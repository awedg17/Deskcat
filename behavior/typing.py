import math
from behavior.base import Behavior


class TypingBehavior(Behavior):
    """Cat reacts to typing with bouncing animation."""

    BOB_SPEED = 14.0
    BOB_AMOUNT = 3.0
    PAW_BOB_SPEED = 18.0
    PAW_BOB_AMOUNT = 6.0

    def __init__(self):
        self._anim_timer = 0.0
        self._was_typing = False

    def update(self, cat, dt: float) -> None:
        typing_now = cat.state.typing_timer > 0

        if typing_now:
            self._anim_timer += dt
            t = self._anim_timer
            cat.state.dirty = True
        elif self._was_typing:
            self._anim_timer = 0.0
            cat.state.dirty = True

        self._was_typing = typing_now
