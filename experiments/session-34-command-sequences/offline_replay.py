import runpy
import socket
import sys


def deny(*args, **kwargs):
    raise RuntimeError("Network disabled for canonical replay")


socket.socket = deny
socket.create_connection = deny
socket.getaddrinfo = deny
socket.gethostbyname = deny
socket.gethostbyname_ex = deny
sys.argv = ["d4x.command_sequences", "--output", sys.argv[1]]
runpy.run_module("d4x.command_sequences", run_name="__main__")
