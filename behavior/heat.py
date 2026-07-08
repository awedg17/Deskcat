from core.constants import (
    HEAT_COOLDOWN_IDLE_SECONDS,
    HEAT_COOLDOWN_RATE_PER_SEC,
    HEAT_STATE_THRESHOLDS,
    POST_EXPLOSION_PAUSE_SECONDS,
)
from behavior.base import Behavior


class HeatBehavior(Behavior):
    """Heat management and state transitions."""

    def __init__(self):
        self._no_key_timer = 0.0
        self._explosion_timer = 0.0

    def update(self, cat, dt: float) -> None:
        # ------------------------------
        # Explosion state (highest priority)
        # ------------------------------
        if self._explosion_timer > 0:
            self._explosion_timer -= dt

            if cat.state.heat_state != "explosion":
                cat.state.heat_state = "explosion"
                cat.state.dirty = True

            # Hold burnt sprite until timer finishes
            if self._explosion_timer <= 0:
                cat.state.heat = HEAT_STATE_THRESHOLDS["fire"]

            return

        # ------------------------------
        # Typing / idle tracking
        # ------------------------------
        if cat.state.typing_timer > 0:
            self._no_key_timer = 0.0
        else:
            self._no_key_timer += dt

        # ------------------------------
        # Heat cooldown
        # ------------------------------
        if (
            self._no_key_timer >= HEAT_COOLDOWN_IDLE_SECONDS
            and cat.state.heat > 0
        ):
            cat.state.heat = max(
                0.0,
                cat.state.heat - HEAT_COOLDOWN_RATE_PER_SEC * dt,
            )
            cat.state.dirty = True

        # ------------------------------
        # Calculate heat state
        # ------------------------------
        heat = cat.state.heat
        new_state = "normal"

        for state_name, threshold in sorted(
            HEAT_STATE_THRESHOLDS.items(),
            key=lambda x: x[1],
        ):
            if heat >= threshold:
                new_state = state_name

        # ------------------------------
        # Enter explosion
        # ------------------------------
        if (
            new_state == "explosion"
            and cat.state.heat_state != "explosion"
        ):
            self._explosion_timer = POST_EXPLOSION_PAUSE_SECONDS
            cat.state.heat_state = "explosion"
            cat.state.dirty = True
            return

        # ------------------------------
        # Normal transition
        # ------------------------------
        if new_state != cat.state.heat_state:
            cat.state.heat_state = new_state
            cat.state.dirty = True