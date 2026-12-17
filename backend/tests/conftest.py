import os
import tempfile
from pathlib import Path

import pytest

# Configure storage before importing the application. Never open a developer's database.
scratch = tempfile.TemporaryDirectory()
os.environ.update(
    DATABASE_URL="sqlite:///" + (Path(scratch.name) / "test.db").as_posix(),
    DEMO_MODE="true",
    REQUESTS_PER_MINUTE="2000",
)


@pytest.fixture(scope="session")
def client():
    from backend.app.database import engine
    from backend.app.main import app
    from fastapi.testclient import TestClient

    with TestClient(app) as c:
        yield c
    engine.dispose()
    scratch.cleanup()


@pytest.fixture
def cid(client):
    return client.get("/api/competitors").json()[0]["id"]
