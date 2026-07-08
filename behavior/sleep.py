from core.constants import IDLE_YAWN_SLEEP_AFTER, IDLE_DEEP_SLEEP_AFTER
from behavior.base import Behavior


class SleepBehavior(Behavior):
    """Idle tracking and sleep state management."""

    def __init__(self):
        self._yawn_triggered = False
        self._deep_sleep_triggered = False

    def update(self, cat, dt: float) -> None:
        cat.state.idle_seconds += dt

        if cat.state.idle_seconds >= IDLE_DEEP_SLEEP_AFTER:
            if cat.state.sleep_stage != "deep_sleep":
                cat.state.sleep_stage = "deep_sleep"
                cat.state.dirty = True

        elif cat.state.idle_seconds >= IDLE_YAWN_SLEEP_AFTER:
            if cat.state.sleep_stage != "sleeping":
                cat.state.sleep_stage = "sleeping"
                cat.state.dirty = True

        elif cat.state.idle_seconds < IDLE_YAWN_SLEEP_AFTER:
            if cat.state.sleep_stage != "awake":
                cat.state.sleep_stage = "awake"
                cat.state.dirty = True

    def force_sleep(self, cat) -> None:
        """Force sleep on system suspend."""
        cat.state.sleep_stage = "sleeping"
        cat.state.idle_seconds = IDLE_YAWN_SLEEP_AFTER
        cat.state.dirty = True

    def force_wake(self, cat) -> None:
        """Force wake on system resume."""
        cat.state.sleep_stage = "awake"
        cat.state.idle_seconds = 0.0
        cat.state.dirty = True
