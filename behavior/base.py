from abc import ABC, abstractmethod


class Behavior(ABC):
    """Base behavior. Owns specific state fields, updates them on each tick."""

    @abstractmethod
    def update(self, cat, dt: float) -> None:
        """Update cat state based on elapsed time dt."""
        ...
