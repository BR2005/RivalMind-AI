"""Own both test servers. Never point reset actions at a developer workspace."""

import os
from pathlib import Path
import socket
import subprocess
import tempfile
import threading
import time
import sys
import uvicorn


def main():
    root = Path(__file__).resolve().parents[1]
    os.chdir(root)
    sys.path.insert(0, str(root))
    with tempfile.TemporaryDirectory() as temp:
        web = "http://127.0.0.1:5189"
        api = "http://127.0.0.1:8019"
        os.environ.update(
            DATABASE_URL="sqlite:///" + (Path(temp) / "e2e.db").as_posix(),
            DEMO_MODE="true",
            REQUESTS_PER_MINUTE="1200",
            FRONTEND_URL=web,
            BACKEND_URL=api,
            VITE_API_URL=api + "/api",
        )
        from backend.app.main import app
        from backend.app.database import engine

        server = uvicorn.Server(uvicorn.Config(app, log_level="warning"))
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 8019))
            thread = threading.Thread(
                target=server.run, kwargs={"sockets": [sock]}, daemon=True
            )
            thread.start()
            proc = subprocess.Popen(
                [
                    "node",
                    "node_modules/vite/bin/vite.js",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    "5189",
                    "--strictPort",
                ],
                cwd=root / "frontend",
            )
            try:
                for i in range(100):
                    if proc.poll() is not None or not thread.is_alive():
                        raise RuntimeError("Test servers failed to start")
                    if server.started:
                        try:
                            with socket.create_connection(
                                ("127.0.0.1", 5189), timeout=0.3
                            ):
                                break
                        except OSError:
                            pass
                    time.sleep(0.2)
                else:
                    raise TimeoutError("Test servers did not start")
                return subprocess.call(
                    [
                        "node",
                        "node_modules/@playwright/test/cli.js",
                        "test",
                        *sys.argv[1:],
                    ],
                    cwd=root / "frontend",
                )
            finally:
                proc.terminate()
                proc.wait(timeout=10)
                server.should_exit = True
                thread.join(timeout=10)
                engine.dispose()


if __name__ == "__main__":
    sys.exit(main())
