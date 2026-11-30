"""Deny Python networking while reproducing ADR 0042."""

import socket
import sys
from pathlib import Path

from d4x.experience_bank import run


def denied(*args: object, **kwargs: object) -> None:
    raise RuntimeError("network disabled for ADR 0042")


socket.socket = denied  # type: ignore[assignment]
socket.create_connection = denied  # type: ignore[assignment]
socket.getaddrinfo = denied  # type: ignore[assignment]
socket.gethostbyname = denied  # type: ignore[assignment]
socket.gethostbyname_ex = denied  # type: ignore[assignment]
socket.gethostbyaddr = denied  # type: ignore[assignment]
run(Path(sys.argv[1]))
