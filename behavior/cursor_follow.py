import math
from core.layout import CatLayout
from behavior.base import Behavior


class CursorFollowBehavior(Behavior):
    """Eyes and head follow cursor position."""

    def update(self, cat, dt: float) -> None:
        if cat.state.sleep_stage in ("sleeping", "deep_sleep"):
            return

        if not cat.state.is_hovered:
            return

        cat.state.dirty = True
