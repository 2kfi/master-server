#!/usr/bin/env python3
"""Black-box protocol tests for alterware-master.

Starts the real binary on a loopback UDP port and drives it with raw DP packets.
No third-party dependencies, no game client, no network access beyond loopback.
"""

from __future__ import annotations

import argparse
import os
import socket
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BINARY = ROOT / "build/bin/amd64/release/alterware-master"
PREFIX = b"\xff\xff\xff\xff"
EOT = b"\\EOT\x00\x00\x00"


def free_udp_port() -> int:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


class Server:
    def __init__(self, binary: Path, workdir: Path, port: int, env: dict | None = None):
        self.log_path = workdir / "server.log"
        self._log = open(self.log_path, "wb")
        self.proc = subprocess.Popen(
            [str(binary), str(port)],
            cwd=workdir,
            stdout=self._log,
            stderr=subprocess.STDOUT,
            env={**os.environ, **(env or {})},
        )
        self.port = port

    def wait_ready(self, timeout: float = 5.0) -> None:
        # The kill-list test blocks every command, so readiness is taken from the startup log.
        deadline = time.time() + timeout
        while time.time() < deadline:
            if self.proc.poll() is not None:
                raise RuntimeError(f"server exited during startup:\n{self.log()}")
            if "Creating socket on port" in self.log():
                time.sleep(0.05)
                return
            time.sleep(0.05)
        raise RuntimeError(f"server did not start within {timeout}s:\n{self.log()}")

    def log(self) -> str:
        self._log.flush()
        return self.log_path.read_text(errors="replace")

    def stop(self) -> None:
        if self.proc.poll() is None:
            self.proc.send_signal(subprocess.signal.SIGINT)
            try:
                self.proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait(timeout=3)
        self._log.close()

    def __enter__(self) -> "Server":
        self.wait_ready()
        return self

    def __exit__(self, *exc) -> None:
        self.stop()


class Client:
    def __init__(self, port: int):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(("127.0.0.1", 0))
        self.sock.settimeout(1.0)
        self.target = ("127.0.0.1", port)
        self.port = self.sock.getsockname()[1]

    def send(self, data: bytes) -> None:
        self.sock.sendto(PREFIX + data, self.target)

    def recv(self, timeout: float = 1.0) -> bytes:
        self.sock.settimeout(timeout)
        data, _ = self.sock.recvfrom(65535)
        return data

    def __enter__(self) -> "Client":
        return self

    def __exit__(self, *exc) -> None:
        self.sock.close()


def parse_servers(payload: bytes) -> list[tuple[str, int]]:
    body = payload[len(PREFIX):]
    prefix = b"getserversResponse "
    assert body.startswith(prefix), f"unexpected response: {body[:40]!r}"
    body = body[len(prefix):]
    assert body.endswith(EOT), f"missing EOT terminator: {body[-16:]!r}"
    body = body[: -len(EOT)]

    servers = []
    while body:
        assert body[0:1] == b"\\", f"bad entry marker: {body[:8]!r}"
        ip_raw = body[1:5]
        port_raw = body[5:7]
        servers.append((socket.inet_ntoa(ip_raw), struct.unpack("!H", port_raw)[0]))
        body = body[7:]
    return servers


def getservers(client: Client, game: str = "IW5", protocol: int = 1) -> list[tuple[str, int]]:
    client.send(f"getservers {game} {protocol}".encode())
    return parse_servers(client.recv())


def start_server(binary: Path, workdir: Path, env: dict | None = None) -> Server:
    return Server(binary, workdir, free_udp_port(), env)


def register(client: Client, game: str = "IW5", protocol: int = 1, hostname: str = "Test Server") -> None:
    client.send(b"heartbeat")
    getinfo = client.recv()
    assert getinfo.startswith(PREFIX + b"getinfo "), f"unexpected getinfo: {getinfo!r}"
    challenge = getinfo[len(PREFIX) + len(b"getinfo "):].strip(b"\x00 ").decode()
    info = (
        f"\\gamename\\{game}\\protocol\\{protocol}\\clients\\2\\bots\\0"
        f"\\hostname\\{hostname}\\challenge\\{challenge}"
    )
    client.send(b"infoResponse " + info.encode())


def test_empty_getservers(binary: Path) -> None:
    with tempfile.TemporaryDirectory() as tmp, Server(binary, Path(tmp), free_udp_port()) as server:
        with Client(server.port) as client:
            assert getservers(client) == []


def test_getbots(binary: Path) -> None:
    with tempfile.TemporaryDirectory() as tmp, Server(binary, Path(tmp), free_udp_port()) as server:
        with Client(server.port) as client:
            client.send(b"getbots")
            payload = client.recv()
            assert payload.startswith(PREFIX + b"getbotsResponse "), payload[:40]
            assert b"momo5502" in payload
            assert payload.count(b"\n") >= 100


def test_survives_garbage(binary: Path) -> None:
    with tempfile.TemporaryDirectory() as tmp, Server(binary, Path(tmp), free_udp_port()) as server:
        with Client(server.port) as client:
            client.sock.sendto(b"not a dp packet", ("127.0.0.1", server.port))
            client.sock.sendto(b"\xff\xff\xff\xff", ("127.0.0.1", server.port))
            client.sock.sendto(b"\xff\xff\xff\xffboost", ("127.0.0.1", server.port))
            assert server.proc.poll() is None
            client.send(b"getbots")
            assert client.recv().startswith(PREFIX + b"getbotsResponse ")


def test_registration(binary: Path) -> None:
    with tempfile.TemporaryDirectory() as tmp, Server(binary, Path(tmp), free_udp_port()) as server:
        with Client(server.port) as game:
            register(game)
            time.sleep(0.1)
            with Client(server.port) as browser:
                servers = getservers(browser)
                assert servers == [("127.0.0.1", game.port)], servers


def test_wrong_challenge_rejected(binary: Path) -> None:
    with tempfile.TemporaryDirectory() as tmp, Server(binary, Path(tmp), free_udp_port()) as server:
        with Client(server.port) as game:
            game.send(b"heartbeat")
            game.recv()
            game.send(
                b"infoResponse \\gamename\\IW5\\protocol\\1\\clients\\1\\bots\\0"
                b"\\hostname\\Liars\\challenge\\deadbeef"
            )
            time.sleep(0.1)
            with Client(server.port) as browser:
                assert getservers(browser) == []


def test_kill_list_blocks(binary: Path) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        workdir = Path(tmp)
        (workdir / "kill.txt").write_text("127.0.0.1 integration test\n")
        with Server(binary, workdir, free_udp_port()) as server:
            with Client(server.port) as client:
                client.send(b"getbots")
                try:
                    client.recv(0.5)
                    raise AssertionError("server answered a kill-listed address")
                except socket.timeout:
                    pass


def test_invalid_port_argument(binary: Path) -> None:
    for value in ("70000", "abc", "-1", "0"):
        proc = subprocess.run(
            [str(binary), value],
            capture_output=True,
            timeout=5,
        )
        assert proc.returncode != 0, f"accepted invalid port {value!r} and exited {proc.returncode}"


def test_per_ip_limit_rejects(binary: Path) -> None:
    env = {"AW_MAX_SERVERS_PER_IP": "1", "AW_MAX_SERVERS_PER_GAME": "0"}
    with tempfile.TemporaryDirectory() as tmp, start_server(binary, Path(tmp), env) as server:
        with Client(server.port) as first:
            register(first)
            with Client(server.port) as second:
                # The heartbeat is refused at insertion, so no getinfo challenge is sent.
                second.send(b"heartbeat")
                time.sleep(0.2)
                with Client(server.port) as browser:
                    servers = getservers(browser)
                    assert servers == [("127.0.0.1", first.port)], servers
                try:
                    second.recv(timeout=0.2)
                    raise AssertionError("rejected heartbeat still got a reply")
                except TimeoutError:
                    pass


def test_per_ip_limit_zero_is_unlimited(binary: Path) -> None:
    env = {"AW_MAX_SERVERS_PER_IP": "0", "AW_MAX_SERVERS_PER_GAME": "0"}
    with tempfile.TemporaryDirectory() as tmp, start_server(binary, Path(tmp), env) as server:
        clients = []
        try:
            for _ in range(3):
                client = Client(server.port)
                clients.append(client)
                register(client)
            time.sleep(0.1)
            with Client(server.port) as browser:
                ports = sorted(port for _, port in getservers(browser))
                assert ports == sorted(client.port for client in clients), ports
        finally:
            for client in clients:
                client.sock.close()


def test_per_game_limit_evicts_oldest(binary: Path) -> None:
    env = {"AW_MAX_SERVERS_PER_IP": "0", "AW_MAX_SERVERS_PER_GAME": "1"}
    with tempfile.TemporaryDirectory() as tmp, start_server(binary, Path(tmp), env) as server:
        with Client(server.port) as first:
            register(first, hostname="Oldest")
            time.sleep(0.05)
            with Client(server.port) as second:
                register(second, hostname="Newest")
                time.sleep(0.4)
                with Client(server.port) as browser:
                    servers = getservers(browser)
                    assert servers == [("127.0.0.1", second.port)], servers


def test_per_game_limit_is_per_game(binary: Path) -> None:
    env = {"AW_MAX_SERVERS_PER_IP": "0", "AW_MAX_SERVERS_PER_GAME": "1"}
    with tempfile.TemporaryDirectory() as tmp, start_server(binary, Path(tmp), env) as server:
        with Client(server.port) as iw5, Client(server.port) as iw4:
            register(iw5, game="IW5")
            register(iw4, game="IW4")
            time.sleep(0.4)
            with Client(server.port) as browser:
                assert getservers(browser, "IW5", 1) == [("127.0.0.1", iw5.port)]
                assert getservers(browser, "IW4", 1) == [("127.0.0.1", iw4.port)]


def test_invalid_limit_falls_back(binary: Path) -> None:
    env = {"AW_MAX_SERVERS_PER_IP": "not-a-number"}
    with tempfile.TemporaryDirectory() as tmp, start_server(binary, Path(tmp), env) as server:
        with Client(server.port) as client:
            register(client)
            assert "Ignoring invalid AW_MAX_SERVERS_PER_IP" in server.log()
            with Client(server.port) as browser:
                assert getservers(browser) == [("127.0.0.1", client.port)]


TESTS = [
    test_empty_getservers,
    test_getbots,
    test_survives_garbage,
    test_registration,
    test_wrong_challenge_rejected,
    test_kill_list_blocks,
    test_invalid_port_argument,
    test_per_ip_limit_rejects,
    test_per_ip_limit_zero_is_unlimited,
    test_per_game_limit_evicts_oldest,
    test_per_game_limit_is_per_game,
    test_invalid_limit_falls_back,
]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, default=DEFAULT_BINARY)
    args = parser.parse_args()

    if not args.binary.exists():
        print(f"missing binary: {args.binary}")
        return 2

    failures = 0
    for test in TESTS:
        try:
            test(args.binary)
            print(f"PASS {test.__name__}")
        except Exception as error:  # noqa: BLE001 - test runner reports every failure
            failures += 1
            print(f"FAIL {test.__name__}: {error}")

    print(f"\n{len(TESTS) - failures}/{len(TESTS)} tests passed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
