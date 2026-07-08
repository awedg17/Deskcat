import random
from dataclasses import dataclass, field
from typing import Dict, List


@dataclass
class CatState:
    """Central cat state. Each behavior owns specific fields."""

    cursor_x: float = 0.0
    cursor_y: float = 0.0
    window_x: float = 0.0
    window_y: float = 0.0
    is_hovered: bool = False

    typing_timer: float = 0.0
    typing_offset: float = 0.0
    paw_left_offset: float = 0.0
    paw_right_offset: float = 0.0

    scroll_delta: float = 0.0
    stretch_offset: float = 0.0

    heat: float = 0.0
    heat_state: str = "normal"

    idle_seconds: float = 0.0
    sleep_stage: str = "awake"

    eyes_closed: bool = False
    tail_wag: bool = False
    is_blinking: bool = False

    reminder_open: bool = False

    is_burnt: bool = False
    reminder_open: bool = False

    particles: List[dict] = field(default_factory=list)
    active_notification: Dict = field(default_factory=dict)

    dirty: bool = True


class Cat:
    """Cat object. Owns state, sprite loader reference, and behaviors."""

    def __init__(self, sprite_loader, scale: float = 1.0):
        self.state = CatState()
        self.sprite_loader = sprite_loader
        self.scale = scale
        self.behaviors: List = []

    def add_behavior(self, behavior) -> None:
        self.behaviors.append(behavior)

    def update(self, dt: float, input_events: list) -> bool:
        """Update cat state. Returns True if dirty."""
        self.state.dirty = False

        for event in input_events:
            self._apply_input_event(event)

        for behavior in self.behaviors:
            behavior.update(self, dt)

        if self.state.typing_timer > 0:
            self.state.typing_timer -= dt

        if self.state.typing_timer < 0:
            self.state.typing_timer = 0

        return self.state.dirty

    def _apply_input_event(self, event: dict) -> None:
        """Apply input event to state."""
        event_type = event.get("type")

        if self.state.heat_state == "explosion":
            return  

        if event_type == "key" and self.state.heat_state != "explosion":
            self.state.typing_timer = 0.55
            self.state.heat = min(100.0, self.state.heat + event.get("amount", 0))
            self.state.idle_seconds = 0.0
            self.state.dirty = True

        elif event_type == "mouse_move":
            self.state.cursor_x = event["x"]
            self.state.cursor_y = event["y"]
            self.state.idle_seconds = 0.0
            self.state.dirty = True

        elif event_type == "scroll":
            self.state.scroll_delta += event["delta"]
            self.state.idle_seconds = 0.0
            self.state.dirty = True

    def spawn_particle(self, ptype: str, x: float, y: float, vy: float, life: float) -> None:
        """Spawn particle."""
        from core.constants import PARTICLE_MAX

        if len(self.state.particles) >= PARTICLE_MAX:
            return

        self.state.particles.append({
            "type": ptype,
            "x": x + random.uniform(-4, 4),
            "y": y,
            "vy": vy,
            "age": 0.0,
            "life": life,
        })
        self.state.dirty = True

    def mark_dirty(self) -> None:
        self.state.dirty = True
