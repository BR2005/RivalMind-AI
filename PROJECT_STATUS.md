# RivalMind AI delivery status

Local validation on Windows · 17 December 2026 · Cyber Devils · Bharath Ram S

## Ready to demonstrate offline

Run the [Windows launcher](SETUP_WINDOWS.md) and open [the app](http://127.0.0.1:5173). Use the [three-minute rehearsal](DEMO_SCRIPT.md). The original standalone HTML, Python bridge and replay test are preserved. A copy of their original instructions is in docs/LEGACY_REPLAY.md.

- The dashboard, onboarding, selected competitor, interactive timeline, product predictions, recommendation decisions, outcomes, replay, side-by-side evaluation, source evidence, memory history and report exports share the same SQLite store.
- The synthetic scenario has 55 observations, three competitors and six months. Demo Mode — Synthetic Data is always identified. Demo simulation is local and separated from live records.
- Monitoring schedules, content comparisons, manual evidence, market matrix, deterministic business simulation, usage estimates and question answering are implemented. Replay uses chronological rules. Model-powered interpretation is opt-in with server credentials.
- The distinction between observed facts and hypotheses is maintained even when a provider is unavailable. A price comparison or market gap is a lead for investigation. The system cannot know a competitor's confidential plans.

## Recorded checks

| Check | Result |
| --- | --- |
| Backend pytest | 33 passed and one credentialed Hindsight test skipped. One Starlette TestClient deprecation warning for its HTTPX transport. |
| Backend Ruff | Passed |
| Frontend type checking, ESLint and production build | Passed |
| Browser E2E in Chrome | Three journeys passed including mobile width checks, manual evidence, reset confirmation, monitoring, comparison, founder feedback and downloads |
| Original Python Playwright script | Passed |
| Compiled assets | Browser smoke test rendered overview, replay, evaluation and usage |
| Public website and RSS | The WordPress newsroom smoke test extracted five dated events into a temporary isolated live workspace. No API keys were used. Counts will vary with the feed. |
| Hindsight | Installed SDK signatures and controlled success, failure, bank isolation and changed-decision contracts checked. Live retain, recall and reflect still unverified. |
| Groq and Tavily | HTTP contracts exercised with controlled responses. No credentialed requests made. |
| Band | CLI version 0.4.18 detected. Desktop workflow, event usage and compliance remain unverified. |
| Docker | Compose configuration validation passed. Docker Engine was unavailable so images and container runtime were not tested. |
| Remote services | No deployment, publication, messages, submissions or external account setup performed. |

For the optional public research check, run the following command. It fetches the [public WordPress newsroom](https://wordpress.org/news/) and linked pages under the app's normal limits. It overrides provider settings and uses a temporary database.

~~~powershell
.\.venv\Scripts\python.exe -m scripts.check_public
~~~

## Remaining work and constraints

- For full live use configure HINDSIGHT_URL, any required HINDSIGHT_API_KEY, TAVILY_API_KEY, GROQ_API_KEY and GROQ_MODEL. Complete the [live verification steps](HINDSIGHT_INTEGRATION.md) and [Band checklist](CONTENT_GUIDE_CHECKLIST.md) before claiming either at the event.
- Public research is conservative. Name matching, event classification, contradiction matching, threat labels, initial forecasts and title deduplication are heuristics. Social results depend on indexed excerpts and profile links. Dedicated social APIs, transcript harvesting, alternate search providers, image analysis and the optional knowledge graph are omitted.
- Structured Groq analysis has a validated citation allowlist. Human review is still needed for meaning, relevant scope, date quality and contradictions. Hindsight can be unavailable or return incomplete context. Real-world calibration and independent accuracy remain open.
- The demonstration is single-owner. There is no public account authentication. Keep the app local. SQLite and one backend worker are the tested path. PostgreSQL, Vercel, Render and multi-process operation are unverified. Schedules run only while the API is running.
- Report metrics, recommendations and current verification history are snapshots at report time. Use Historical Replay for cutoff-only comparisons. Period filters in reports select evidence. They do not roll back the current founder profile or assessment history.
- Use evidence you have permission to process. Model services receive business context in live mode. Review all exports before sharing. Demo reset affects local demo records only.
