from behavior.base import Behavior


class ScrollBehavior(Behavior):
    """Body stretches when scrolling."""

    SCROLL_STRETCH_STEP = 14.0
    SCROLL_STRETCH_MAX = 300.0
    SCROLL_STRETCH_EASE_SPEED = 6.0

    def update(self, cat, dt: float) -> None:
        delta = cat.state.scroll_delta
        if delta != 0:
            target_change = delta * self.SCROLL_STRETCH_STEP
            cat.state.stretch_offset = max(
                -self.SCROLL_STRETCH_MAX,
                min(self.SCROLL_STRETCH_MAX, cat.state.stretch_offset + target_change),
            )
            cat.state.scroll_delta = 0
            cat.state.dirty = True

        offset = cat.state.stretch_offset
        if abs(offset) > 0.01:
            cat.state.stretch_offset = offset * max(0.0, 1.0 - self.SCROLL_STRETCH_EASE_SPEED * dt)
            cat.state.dirty = True
        elif offset != 0:
            cat.state.stretch_offset = 0.0
            cat.state.dirty = True
