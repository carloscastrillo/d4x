import socket
import sys
from pathlib import Path


def denied(*args: object, **kwargs: object) -> None:
    raise RuntimeError("network denied")


socket.socket = denied  # type: ignore[assignment]
socket.create_connection = denied  # type: ignore[assignment]
socket.getaddrinfo = denied  # type: ignore[assignment]
from d4x.watchdog import write_trace  # noqa: E402

write_trace(Path(sys.argv[1]))
