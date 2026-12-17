# Hindsight in RivalMind

The [official Python client](https://hindsight.ai/oss/sdks/python) is pinned to hindsight-client 1.3.2. The [adapter](backend/app/memory.py) uses the synchronous SDK in FastAPI worker threads. A new client is closed after each operation. Inspect the SDK [project](https://github.com/vectorize-io/hindsight) for deployment options.

## Configure and verify

1. Provision a Hindsight project or a dedicated self-hosted instance. Use the instance's actual API base URL as HINDSIGHT_URL and the project's private HINDSIGHT_API_KEY when needed. An unauthenticated local deployment may leave the key blank. Tune REQUEST_TIMEOUT if ingestion or reflection takes longer than the default.
2. Set DEMO_MODE=false and restart. The empty live workspace must have its own founder profile and competitor. Configure Tavily and Groq independently.
3. The opt-in test below sends one synthetic observation and creates a persistent test bank. It can incur provider charges. Run only on a project intended for rehearsal.

~~~powershell
$env:RUN_LIVE_HINDSIGHT = '1'
.\.venv\Scripts\python.exe -m pytest backend\tests\test_live.py -m live -q
Remove-Item Env:RUN_LIVE_HINDSIGHT
~~~

4. Run research against a permitted site. In Memory Explorer check the bank, status and timestamps for each operation. Ask which forecast was incorrect and inspect the returned facts. An empty recall may mean indexing is incomplete. Retry after ingestion. A failed call records Unavailable. Credentials alone cannot establish a successful call.

## How the implementation uses memory

- **[Retain](https://hindsight.ai/oss/developer/api/retain)** writes a stable event document with date, category, headline and source URLs. A workspace-specific bank ID includes the competitor UUID. Identity and preferences use the identity document. Forecasts, recommendations, decisions, business outcomes and corrections get separate documents. Repeated identical successful retains are skipped.
- **[Recall](https://hindsight.ai/oss/developer/api/recall)** retrieves context before analysis and chat. Strategy passes actual returned text to both the evidence threshold and the optional Groq prompt. A retrieved miss increases the live threshold from two to three signal types. Founder outcomes are available as context and are checked against local records. No returned memories means no retrieved lesson.
- **[Reflect](https://hindsight.ai/oss/developer/api/reflect)** asks for patterns, contradictions, uncertainties and opportunities. Its text appears separately from the evidence ledger and is input to optional model synthesis. A reflection cannot independently verify a forecast.

~~~python
client.retain(bank_id=bank, content=text, document_id=doc,
              metadata={"workspace": cfg.space, "company": cid, "record": doc})
response = client.recall(bank_id=bank, query=text, max_tokens=1300)
facts = [item.text for item in response.results]
reflection = client.reflect(bank_id=bank, query=text, max_tokens=500).text
~~~

The server stores operation status, local latency, available token counts, text and linked event IDs. Older live history for replay has a separate bank suffix derived from the cutoff and the document hash. Replay retrieves from this bank only. Bounded history may omit older context. Replay uses deterministic decisions to avoid future knowledge from a generative model.

## What was tested

The offline path never contacts Hindsight. The local tests use the installed SDK's real method signatures with controlled responses. They verify deduplication, isolation, provider errors and a change in the launch decision when a past miss is returned. The credentialed test was skipped. No live success or model retraining is claimed. Keep provider data retention in mind when entering business outcomes. Reset Demo has no effect on external banks.
