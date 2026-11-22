"""Scripted controls, deliberately not learned policies."""

import random

from d4x.sim import Action, Observation


class RandomPolicy:
    """Sample wheel commands independently and hold for ten steps."""

    def __init__(self, seed: int) -> None:
        self.rng = random.Random(f"d4x-policy-v1:{seed}")
        self.steps = 0
        self.action: Action = (0.0, 0.0)

    def __call__(self, observation: Observation) -> Action:
        if self.steps % 10 == 0:
            self.action = (self.rng.uniform(-1, 1), self.rng.uniform(-1, 1))
        self.steps += 1
        return self.action


def heuristic(observation: Observation) -> Action:
    """Drive forward unless the three ideal distance rays suggest turning."""
    right, front, left = observation.ranges_m
    if min(right, front, left) < 0.5:
        return (-0.4, 0.4) if left >= right else (0.4, -0.4)
    return (0.65, 0.65)
