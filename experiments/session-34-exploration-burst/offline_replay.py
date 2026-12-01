"""Run a complete burst experiment with Python network entry points denied."""

import argparse
import socket
from pathlib import Path

from d4x.exploration_burst import run


def denied(*args: object, **kwargs: object) -> None:
    raise RuntimeError("Network denied during offline replay")


socket.socket = denied
socket.create_connection = denied
socket.getaddrinfo = denied
parser = argparse.ArgumentParser()
parser.add_argument("output", type=Path)
args = parser.parse_args()
run(
    Path("experiments/exploration-burst.toml"),
    Path("experiments/reaching.toml"),
    Path("experiments/session-06-goals/goals.json"),
    args.output,
)
