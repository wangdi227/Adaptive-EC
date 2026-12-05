"""Single-host TCP and fsync-backed storage endpoints for end-to-end trials.

The endpoints deliberately use the operating-system TCP stack and real files.
They are not a substitute for a physical multi-machine deployment; their role
is to close the gap between component-only measurements and the calibrated
large-scale event model.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import socket
import socketserver
import struct
import threading


HEADER = struct.Struct("!I")
SAFE_KEY = re.compile(r"^[A-Za-z0-9_.-]+$")


def _recv_exact(sock: socket.socket, size: int) -> bytes:
    parts: list[bytes] = []
    remaining = size
    while remaining:
        part = sock.recv(remaining)
        if not part:
            raise ConnectionError("connection closed before the message completed")
        parts.append(part)
        remaining -= len(part)
    return b"".join(parts)


def _send_message(
    sock: socket.socket, metadata: dict[str, object], payload: bytes = b""
) -> None:
    encoded = json.dumps(metadata, separators=(",", ":")).encode("utf-8")
    sock.sendall(HEADER.pack(len(encoded)))
    sock.sendall(encoded)
    if payload:
        sock.sendall(payload)


def _recv_message(sock: socket.socket) -> tuple[dict[str, object], bytes]:
    header_size = HEADER.unpack(_recv_exact(sock, HEADER.size))[0]
    metadata = json.loads(_recv_exact(sock, header_size).decode("utf-8"))
    payload_size = int(metadata.get("payload_size", 0))
    return metadata, _recv_exact(sock, payload_size) if payload_size else b""


class _NodeHandler(socketserver.BaseRequestHandler):
    def handle(self) -> None:
        request, payload = _recv_message(self.request)
        server = self.server
        assert isinstance(server, _NodeServer)
        command = str(request["command"])
        key = str(request.get("key", ""))
        if key and not SAFE_KEY.fullmatch(key):
            _send_message(self.request, {"ok": False, "error": "invalid key"})
            return
        try:
            if command == "PUT":
                if len(payload) != int(request["payload_size"]):
                    raise ValueError("payload length mismatch")
                path = server.data_dir / key
                temporary = server.data_dir / f".{key}.tmp-{threading.get_ident()}"
                with temporary.open("wb") as output:
                    output.write(payload)
                    output.flush()
                    os.fsync(output.fileno())
                os.replace(temporary, path)
                _send_message(self.request, {"ok": True, "bytes_written": len(payload)})
            elif command == "GET":
                data = (server.data_dir / key).read_bytes()
                _send_message(
                    self.request,
                    {"ok": True, "payload_size": len(data), "bytes_read": len(data)},
                    data,
                )
            elif command == "DELETE":
                (server.data_dir / key).unlink(missing_ok=True)
                _send_message(self.request, {"ok": True})
            else:
                raise ValueError(f"unsupported command: {command}")
        except Exception as exc:
            _send_message(
                self.request,
                {"ok": False, "error": f"{type(exc).__name__}: {exc}"},
            )


class _NodeServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, data_dir: Path):
        data_dir.mkdir(parents=True, exist_ok=True)
        self.data_dir = data_dir
        super().__init__(("127.0.0.1", 0), _NodeHandler)


@dataclass(frozen=True)
class IOResult:
    payload: bytes = b""
    bytes_read: int = 0
    bytes_written: int = 0


class LocalNode:
    def __init__(self, data_dir: Path):
        self._server = _NodeServer(data_dir)
        self._thread = threading.Thread(
            target=lambda: self._server.serve_forever(poll_interval=0.02),
            name=f"storage-node-{self._server.server_address[1]}",
            daemon=True,
        )
        self._thread.start()
        self.address = self._server.server_address
        self._closed = False

    def request(
        self, command: str, *, key: str = "", payload: bytes = b""
    ) -> IOResult:
        if self._closed:
            raise ConnectionError("node is offline")
        with socket.create_connection(self.address, timeout=30.0) as sock:
            sock.settimeout(30.0)
            _send_message(
                sock,
                {
                    "command": command,
                    "key": key,
                    "payload_size": len(payload),
                },
                payload,
            )
            response, response_payload = _recv_message(sock)
        if not bool(response.get("ok")):
            raise RuntimeError(str(response.get("error", "endpoint request failed")))
        return IOResult(
            payload=response_payload,
            bytes_read=int(response.get("bytes_read", 0)),
            bytes_written=int(response.get("bytes_written", 0)),
        )

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(timeout=5.0)


class LocalCluster:
    def __init__(self, root: Path, node_count: int):
        self.nodes = [LocalNode(root / f"node-{index}") for index in range(node_count)]

    def put(self, node: int, key: str, payload: bytes) -> IOResult:
        return self.nodes[node].request("PUT", key=key, payload=payload)

    def get(self, node: int, key: str) -> IOResult:
        return self.nodes[node].request("GET", key=key)

    def fail(self, node: int) -> None:
        self.nodes[node].close()

    def close(self) -> None:
        for node in self.nodes:
            node.close()

    def __enter__(self) -> "LocalCluster":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()
