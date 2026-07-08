import random
from behavior.base import Behavior


class PettingBehavior(Behavior):
    """Cat reacts to petting (hovering and moving mouse on body)."""

    HEART_SPAWN_INTERVAL = 0.15
    HEART_LIFE = 0.8

    def __init__(self):
        self._petting_timer = 0.0
        self._was_petting = False
        self._heart_spawn_timer = 0.0

    def update(self, cat, dt: float) -> None:
        is_petting = cat.state.is_hovered

        if is_petting and not self._was_petting:
            cat.state.eyes_closed = True
            cat.state.tail_wag = True
            cat.state.dirty = True
            self._petting_timer = 0.0
            self._heart_spawn_timer = 0.0

        if is_petting:
            self._petting_timer += dt
            self._heart_spawn_timer += dt
            if self._heart_spawn_timer >= self.HEART_SPAWN_INTERVAL:
                self._heart_spawn_timer = 0.0
                # Spawn heart at random horizontal position above head
                x_offset = random.uniform(-8, 8)
                y_offset = random.uniform(-25, -20)
                vy = random.uniform(-15, -10)
                cat.spawn_particle("heart", x_offset, y_offset, vy=vy, life=self.HEART_LIFE)
        else:
            if self._was_petting:
                cat.state.eyes_closed = False
                cat.state.tail_wag = False
                cat.state.dirty = True

        self._was_petting = is_petting
