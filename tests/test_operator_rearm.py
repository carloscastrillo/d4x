from d4x.operator_rearm import ZERO, Command, Supervisor


def test_duplicate_and_old_session_cannot_apply_changed_payload() -> None:
    s = Supervisor(2)
    s.step(0, operator_token=0, operator_session=2, heartbeat=(2, 0, 0))
    assert s.step(1, command=Command(2, 1, 5, 1, (0.5, 0.5))) == (0.5, 0.5)
    assert s.step(2, command=Command(2, 1, 5, 2, (-1, -1))) == (0.5, 0.5)
    assert s.step(3, command=Command(1, 1, 99, 3, (-1, -1))) == (0.5, 0.5)
    assert s.step(101) == ZERO


def test_fault_precedes_rearm_and_requires_new_command() -> None:
    s = Supervisor(1)
    s.step(0, operator_token=0, operator_session=1, heartbeat=(1, 0, 0))
    s.step(1, command=Command(1, 1, 0, 1, (1, 1)))
    assert s.step(101, operator_token=1, operator_session=1, heartbeat=(1, 1, 101)) == ZERO
    assert s.watchdog.latched
    s.step(102, operator_token=1, operator_session=1, heartbeat=(1, 1, 101))
    assert s.step(103, command=Command(1, 1, 1, 103, (1, 1))) == ZERO
    assert s.step(104, command=Command(1, 2, 1, 104, (1, 1))) == (1, 1)


def test_rearm_requires_fresh_same_session_heartbeat() -> None:
    s = Supervisor(7)
    assert s.step(20, operator_token=0, operator_session=7) == ZERO
    assert s.step(21, operator_token=0, operator_session=7, heartbeat=(6, 1, 21)) == ZERO
    assert s.step(22, operator_token=0, operator_session=7, heartbeat=(7, 1, 11)) == ZERO
    assert s.watchdog.latched
    assert s.step(23, operator_token=0, operator_session=7, heartbeat=(7, 1, 23)) == ZERO
    assert not s.watchdog.latched
    s.step(24, emergency=True)
    s.step(25, operator_token=1, operator_session=7, heartbeat=(7, 1, 25))
    assert s.watchdog.latched
