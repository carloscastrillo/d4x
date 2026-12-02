"""Check that tracing leaves simulation and observations unchanged."""

from d4x.contact_diagnostic import TracedEnv
from d4x.sim import Config, GroundEnv


def test_trace_preserves_motion_and_nested_rays() -> None:
    config = Config(dt_s=0.05, max_steps=44)
    traced, original = TracedEnv(config), GroundEnv(config)
    assert traced.reset(seed=65103) == original.reset(seed=65103)
    for action in ((-0.8, -0.5), (0.2, -0.3), (0.0, 0.0)):
        assert traced.step(action) == original.step(action)
    assert len(traced.trace) == 3
    assert all(t["ranges9_m"][::4] == t["ranges3_m"] for t in traced.trace)
