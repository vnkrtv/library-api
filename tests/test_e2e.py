"""Launch an actual Uvicorn process against a fresh database and use TCP."""

import asyncio
import os
import secrets
import socket
import subprocess
import sys
import time
from collections.abc import Iterator
from pathlib import Path

import httpx
import pytest

from examples.e2e import journey


@pytest.fixture
def live_server(tmp_path: Path, database_url: str) -> Iterator[str]:
    environment = {
        **os.environ,
        "DATABASE_URL": database_url,
        "JWT_SECRET": secrets.token_urlsafe(48),
        "REDIS_URL": "",
    }
    # Pass an already-bound socket to avoid a free-port selection race.
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        url = f"http://127.0.0.1:{sock.getsockname()[1]}"
        with (tmp_path / "uvicorn.log").open("w+") as log:
            process = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "app.main:create_app",
                    "--factory",
                    "--fd",
                    str(sock.fileno()),
                    "--no-proxy-headers",
                ],
                env=environment,
                pass_fds=(sock.fileno(),),
                stdout=log,
                stderr=log,
            )
            try:
                deadline = time.monotonic() + 20
                while time.monotonic() < deadline:
                    if process.poll() is not None:
                        log.seek(0)
                        pytest.fail("Server startup failed:\n" + log.read())
                    try:
                        if (
                            httpx.get(url + "/health", timeout=0.3).status_code
                            == 200
                        ):
                            break
                    except httpx.TransportError:
                        pass
                    time.sleep(0.1)
                else:
                    pytest.fail("Server did not become ready")
                yield url
            finally:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)


def test_real_http_reader_journey(live_server: str) -> None:
    asyncio.run(journey(live_server))
