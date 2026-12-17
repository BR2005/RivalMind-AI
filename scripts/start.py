"""Run both local servers with one command. Invoke from the project root."""

from pathlib import Path
import subprocess
import socket
import threading
import time
import uvicorn
from backend.app.main import app


def main():
    root = Path(__file__).resolve().parents[1]
    vite = root / "frontend/node_modules/vite/bin/vite.js"
    if not vite.exists():
        raise SystemExit("Run npm.cmd --prefix frontend ci first.")
    api = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=8000))
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 8000))
        worker = threading.Thread(
            target=api.run, kwargs={"sockets": [sock]}, daemon=True
        )
        worker.start()
        while worker.is_alive() and not api.started:
            time.sleep(0.1)
        if not api.started:
            raise SystemExit("API failed to start.")
        web = subprocess.Popen(
            ["node", str(vite), "--host", "127.0.0.1", "--strictPort"],
            cwd=root / "frontend",
        )
        try:
            return web.wait()
        except KeyboardInterrupt:
            return 0
        finally:
            if web.poll() is None:
                web.terminate()
                web.wait(timeout=10)
            api.should_exit = True
            worker.join(timeout=15)


if __name__ == "__main__":
    raise SystemExit(main())
