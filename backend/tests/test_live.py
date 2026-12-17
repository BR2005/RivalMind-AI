"""Deliberately opt in. Creates a persistent external test bank."""

import os
from uuid import uuid4

import pytest
from backend.app.core import cfg


@pytest.mark.live
@pytest.mark.skipif(
    os.getenv("RUN_LIVE_HINDSIGHT") != "1" or not cfg.hindsight_url,
    reason="Live Hindsight not opted in or no URL",
)
def test_live_hindsight():
    from hindsight_client import Hindsight

    client = Hindsight(base_url=cfg.hindsight_url, api_key=cfg.hindsight_api_key or None, timeout=90)
    bank = "rivalmind-contract-" + uuid4().hex
    try:
        ack = client.retain(
            bank_id=bank,
            document_id="synthetic-only",
            content="Synthetic test. A hiring forecast was explicitly incorrect. Additional evidence is needed.",
        )
        assert ack.success
        assert client.recall(bank_id=bank, query="Which forecast was incorrect?").results
        assert client.reflect(bank_id=bank, query="What should change after the forecast error?").text
    finally:
        client.close()
