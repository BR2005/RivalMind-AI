from backend.app.database import Competitor, Session, events, get
from backend.app.forecasting import replay


def test_scoped_chat(client, cid):
    def ask(text, **extra):
        return client.post("/api/chat", json={"company_id": cid, "query": text, **extra}).json()

    result = ask("Which competitor poses the greatest threat?")
    assert len({x["company_id"] for x in result["events"]}) == 3
    assert all(x["kind"] == "hire" for x in ask("Why are they hiring?")["events"])
    assert "Insufficient" in ask("What is the sea temperature?")["answer"]
    march = ask("What changed?", start="2026-03-01", end="2026-03-31")
    assert all(e["published"].startswith("2026-03") for e in march["events"])
    assert all("2026-06" not in m for m in march["recalled"])


def test_late_collection_never_in_replay(client, cid):
    with Session() as s:
        c = get(s, Competitor, cid)
        items = events(s, cid)
        for e in items:
            for ref in e["sources"]:
                ref["synthetic"] = False
                ref["created"] = "2026-04-02T00:00:00+00:00"
        assert replay(s, c, 3, True, items)["items"] == []
        assert replay(s, c, 4, True, items)["items"]


def test_all_cases_are_scored(client, cid):
    result = client.post("/api/evaluation/compare", json={"company_id": cid, "month": 6}).json()
    cases = {item["name"]: item for item in result["cases"]}
    assert len(cases) == 3
    assert cases["QuillPeak"]["on"] == cases["QuillPeak"]["off"]
    assert cases["CyberNova"]["on"]["unresolved"] == 1
    assert cases["CyberNova"]["off"]["unresolved"] == 2
