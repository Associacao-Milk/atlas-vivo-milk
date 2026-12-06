"""Process-wide sovereignty guard for the deployed MILK runtime.

Loaded automatically by Python because the canonical root is on PYTHONPATH.
It blocks outbound Python socket connections while preserving loopback IPC.
"""

from __future__ import annotations

import ipaddress
import os
import socket


if os.environ.get("MILK_SOVEREIGN_LOCAL_ONLY") == "1":
    _original_connect = socket.socket.connect
    _original_connect_ex = socket.socket.connect_ex
    _original_create_connection = socket.create_connection

    def _loopback(address: object) -> bool:
        if isinstance(address, str):
            return True  # Local Unix-domain socket path.
        if not isinstance(address, tuple) or not address:
            return False
        host = str(address[0]).strip().lower()
        if host in {"localhost", "ip6-localhost"}:
            return True
        try:
            return ipaddress.ip_address(host).is_loopback
        except ValueError:
            return False

    def _deny_nonlocal(address: object) -> None:
        if not _loopback(address):
            raise PermissionError("MILK_SOVEREIGN_EGRESS_BLOCKED")

    def _connect(self: socket.socket, address: object):
        _deny_nonlocal(address)
        return _original_connect(self, address)

    def _connect_ex(self: socket.socket, address: object):
        _deny_nonlocal(address)
        return _original_connect_ex(self, address)

    def _create_connection(address: object, *args, **kwargs):
        _deny_nonlocal(address)
        return _original_create_connection(address, *args, **kwargs)

    socket.socket.connect = _connect
    socket.socket.connect_ex = _connect_ex
    socket.create_connection = _create_connection
