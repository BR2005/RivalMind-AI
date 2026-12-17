# RivalMind • Eight-hour hackathon rehearsal

Open RivalMind.html directly in Chrome or Edge. No install is needed for offline mode. Start with VelaGate and select January. All companies and events in the replay are fictional. I² Tech Solutions is the example viewer.

## 36-second demo

1. January hiring triggers a February enterprise launch forecast. February explicitly rules it out.
2. In March, toggle Use prior months off and on. The same hiring signal triggers a forecast in isolation. With the miss in memory, the policy waits.
3. Advance to April for a beta and May for a pricing preview. June confirms the May forecast. Open Forecast log to see a miss, an unresolved forecast and a hit.
4. Return to March and add a Product beta signal. The new evidence changes the recommendation. Remove the added signal with ×. Try QuillPeak or switch from Product to Sales.

## How it works

The browser replays dated observations up to the selected month. Its initial policy uses one hiring, beta or pricing observation to forecast availability the following month. After an explicit miss it requires two distinct categories within three months including a beta or price preview. Public launch confirms a forecast. Explicit contrary evidence marks it incorrect. Missing or conflicting outcome evidence leaves it unresolved. The prototype accepts category labels as supplied. It does not classify free text or crawl websites. Added signals change the simulation history. Browser storage is best effort and specific to the browser and origin. Export review saves a JSON snapshot.

## Optional Hindsight reflection

For a live rehearsal use Python 3.11 or 3.12 and a dedicated Hindsight instance. The following PowerShell example assumes a server running locally on port 8888. For Cloud substitute your project's API URL and set HINDSIGHT_API_KEY privately in the environment. Never paste keys into the dashboard.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:HINDSIGHT_URL = "http://localhost:8888"
.\.venv\Scripts\python.exe server.py
```

Open http://127.0.0.1:8091 and click Recall with Hindsight under the brief. This transmits visible observations, source labels and forecast records to your configured provider. Use synthetic inputs only. Each distinct snapshot gets a separate persistent bank to isolate historical cutoffs. Repeated calls can incur usage charges. Allow indexing time before retrying. Look for recalled facts and a generated reflection. The rule engine runs independently of the reflection. A mock bridge test passed. No live provider was used in the recording.

## Verification and scope

For browser checks install Playwright with python -m pip install playwright and python -m playwright install chromium, then run python test_replay.py. The offline demo illustrates a policy change. It does not establish improved prediction accuracy. For the event verify the live integration, follow prebuilt-code rules, use Band AI Desktop as required and demonstrate Hindsight's actual contribution. No automated Band integration is included.
