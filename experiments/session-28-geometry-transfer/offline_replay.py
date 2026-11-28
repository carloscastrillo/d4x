"""Run a geometry-transfer replay with Python networking denied."""

import socket
import sys
from pathlib import Path

from d4x.contextual_effects import run


def denied(*args, **kwargs):
    raise RuntimeError("Network disabled for offline replay")


socket.socket = denied
socket.create_connection = denied
socket.getaddrinfo = denied
socket.gethostbyname = denied
socket.gethostbyname_ex = denied
socket.gethostbyaddr = denied
print(run(Path(sys.argv[1]), True))
