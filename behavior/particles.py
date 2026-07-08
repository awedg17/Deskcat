from behavior.base import Behavior


class ParticleBehavior(Behavior):
    """Update particle lifecycle. Smoke drifts up and fades out."""

    def update(self, cat, dt: float) -> None:
        if not cat.state.particles:
            return

        alive = []
        for particle in cat.state.particles:
            particle["age"] += dt
            particle["y"] += particle["vy"] * dt
            if particle["age"] < particle["life"]:
                alive.append(particle)

        cat.state.particles = alive
        cat.state.dirty = True
