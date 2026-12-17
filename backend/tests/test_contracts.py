"""No outbound network. Verify SDK signatures and provider request/response contracts."""

from datetime import date
from types import SimpleNamespace
from unittest.mock import create_autospec

import hindsight_client
import httpx
import pytest
from backend.app import database as db
from backend.app import memory, services
from backend.app.core import cfg
from backend.app.forecasting import assess
from backend.app.research.web import Reader, check_url


@pytest.fixture
def live_config(client, monkeypatch, request):
    monkeypatch.setattr(cfg, "demo_mode", False)
    monkeypatch.setattr(cfg, "hindsight_url", "http://localhost:8888")
    monkeypatch.setattr(cfg, "hindsight_api_key", "")
    monkeypatch.setattr(cfg, "groq_api_key", "")
    monkeypatch.setattr(cfg, "tavily_api_key", "")
    with db.Session() as s:
        if not s.get(db.Workspace, "live"):
            s.add(db.Workspace(id="live"))
            s.commit()
        c = db.put(s, db.Competitor, name="Contract", identity=request.node.name)
        yield s, c


def test_sdk_contract_and_effect(live_config, monkeypatch):
    s, c = live_config
    sdk = create_autospec(hindsight_client.Hindsight, instance=True)
    sdk.retain.return_value = SimpleNamespace(success=True)
    sdk.recall.return_value = SimpleNamespace(
        results=[SimpleNamespace(text="An incorrect hiring forecast requires more evidence.")]
    )
    sdk.reflect.return_value = SimpleNamespace(text="Product availability remains uncertain.")
    monkeypatch.setattr(hindsight_client, "Hindsight", lambda **kwargs: sdk)
    memory.operate(s, c.id, "retain", "Observation", "fact-1")
    memory.operate(s, c.id, "retain", "Observation", "fact-1")
    assert sdk.retain.call_count == 1 and sdk.retain.call_args.kwargs["document_id"] == "fact-1"
    result = memory.operate(s, c.id, "recall", "past errors")
    assert result["status"] == "Live Hindsight"
    assert memory.operate(s, c.id, "reflect", "trend")["results"][0].startswith("Product")
    assert memory.bank_id(c.id) != memory.bank_id("different")
    assert memory.bank_id(c.id) == sdk.recall.call_args.kwargs["bank_id"]
    items = [
        dict(id=k, title=k, kind=k, published="2026-01-01", verified=True, sources=[{"url": k}])
        for k in ("hire", "beta")
    ]
    assert assess(c.name, items, date(2026, 1, 31), [], True)["state"] == "Forecast"
    assert assess(c.name, items, date(2026, 1, 31), result["results"], True)["state"] == "Abstain"
    memory.historical_recall(s, c.id, "2026-01-31", ["Old signal"], "patterns")
    assert sdk.recall.call_args.kwargs["bank_id"] != result["bank"]
    sdk.recall.side_effect = RuntimeError("Secret provider error")
    r = memory.operate(s, c.id, "recall", "errors")
    assert r["status"] == "Unavailable" and r["results"] == [] and "Secret" not in str(r)


def test_unknown_costs_and_calculation(monkeypatch):
    monkeypatch.setattr(cfg, "input_million_usd", 1)
    monkeypatch.setattr(cfg, "output_million_usd", 2)
    monkeypatch.setattr(cfg, "search_credit_usd", 0.02)
    assert services.costs([{"provider": "Groq"}])["estimated_usd"] is None
    result = services.costs(
        [
            {"provider": "Groq", "input": 1000, "output": 500},
            {"provider": "Tavily", "credits": 1},
            {"provider": "Cache"},
        ]
    )
    assert result["estimated_usd"] == 0.022 and result["hits"] == 1


def test_provider_contracts_and_budget(live_config, monkeypatch):
    s, c = live_config
    monkeypatch.setattr(cfg, "groq_api_key", "testing")
    monkeypatch.setattr(cfg, "groq_model", "test-only")
    monkeypatch.setattr(cfg, "tavily_api_key", "testing")
    monkeypatch.setattr(cfg, "max_search_calls", 1)

    def reply(url, json, **kwargs):
        if "tavily" in url:
            assert json["include_usage"] and json["search_depth"] == "basic"
            response = {
                "usage": {"credits": 1},
                "results": [{"url": "https://example.org", "title": "Contract"}],
            }
        else:
            assert json["response_format"]["type"] == "json_object"
            response = {
                "usage": {"prompt_tokens": 10, "completion_tokens": 15},
                "choices": [{"message": {"content": '{"analysis":"Review the beta","ids":["ref"]}'}}],
            }
        return httpx.Response(200, json=response, request=httpx.Request("POST", url))

    monkeypatch.setattr(services.httpx, "post", reply)
    q = services.Search(s)
    assert q.query("query") == q.query("query")
    assert q.calls == 1
    cached = services.Search(s)
    assert cached.query("query") and not cached.calls
    with pytest.raises(ValueError, match="budget"):
        q.query("different")
    assert services.groq(s, "test", {}, ["ref"]).ids == ["ref"]
    assert services.groq(s, "test", {}, ["forged-id"]) is None


def test_mock_public_job(client, live_config, monkeypatch):
    s, c = live_config
    s.rollback()
    monkeypatch.setattr(cfg, "hindsight_url", "")
    monkeypatch.setattr(
        "backend.app.research.collect.check_url", lambda url, *args: check_url(url, False)
    )

    def read(self, url):
        if url.endswith("/release"):
            return (
                url,
                '<meta property="article:published_time" content="'
                + date.today().isoformat()
                + '"><h1>Acme launches new service</h1><article>New service for small teams</article>',
            )
        return (
            url,
            '<h1>Acme</h1><a href="/release">Release</a><a href="https://github.com/acme">GitHub</a>',
        )

    monkeypatch.setattr(Reader, "read", read)
    r = client.post("/api/research/start", json={"name": "Acme", "website": "https://acme.example"})
    result = client.get("/api/research/" + r.json()["id"] + "/results").json()
    assert result["analysis"]["memory"] == "Not configured"
    assert result["profile"]["socials"] == {"GitHub": "https://github.com/acme"}
    assert result["events"][0]["verified"] and len(result["events"]) == 1
    assert result["analysis"]["state"] == "Launch observed"


def test_demo_never_calls_live_providers(client, monkeypatch):
    def blocked(*a, **kw):
        raise AssertionError("Unexpected network")

    monkeypatch.setattr(services.httpx, "post", blocked)
    monkeypatch.setattr(hindsight_client, "Hindsight", blocked)
    monkeypatch.setattr(Reader, "read", blocked)
    monkeypatch.setattr(cfg, "hindsight_url", "http://localhost:8888")
    r = client.post("/api/research/start", json={"name": "VelaGate"})
    assert client.get("/api/research/" + r.json()["id"] + "/status").json()["status"] == "Completed"
