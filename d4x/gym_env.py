"""Expose the ground simulator through a reward-neutral, single-agent Gymnasium API."""

from typing import Any

import gymnasium as gym
import numpy as np
from numpy.typing import NDArray

from d4x.sim import Config, GroundEnv, Observation


class GroundGymEnv(gym.Env[NDArray[np.float64], NDArray[np.float64]]):
    """Expose normalized sensor observations without pose or map leakage."""

    metadata = {"render_modes": []}

    def __init__(self, config: Config | None = None) -> None:
        self.core = GroundEnv(config if config is not None else Config())
        self.action_space = gym.spaces.Box(-1.0, 1.0, shape=(2,), dtype=np.float64)
        self.observation_space = gym.spaces.Box(0.0, 1.0, shape=(5,), dtype=np.float64)

    def _vector(self, observation: Observation) -> NDArray[np.float64]:
        config = self.core.config
        return np.array(
            [
                min(1.0, observation.time_s / (config.max_steps * config.dt_s)),
                *(distance / config.range_m for distance in observation.ranges_m),
                observation.energy_fraction,
            ],
            dtype=np.float64,
        )

    def reset(
        self, *, seed: int | None = None, options: dict[str, Any] | None = None
    ) -> tuple[NDArray[np.float64], dict[str, Any]]:
        if options:
            raise ValueError("No reset options are supported")
        super().reset(seed=seed)
        scene_seed = seed if seed is not None else int(self.np_random.integers(0, 2**63))
        observation = self.core.reset(seed=scene_seed)
        return self._vector(observation), {"scene_seed": scene_seed}

    def step(
        self, action: NDArray[np.float64]
    ) -> tuple[NDArray[np.float64], float, bool, bool, dict[str, Any]]:
        values = np.asarray(action, dtype=np.float64)
        if values.shape != (2,):
            raise ValueError("Action must have shape (2,)")
        result = self.core.step((float(values[0]), float(values[1])))
        info = {
            "reason": result.reason,
            "safety": result.safety,
            "executed_action": np.array(result.executed, dtype=np.float64),
            "collision": result.collision,
            "energy_used_j": result.energy_used_j,
        }
        return self._vector(result.observation), 0.0, result.terminated, result.truncated, info
