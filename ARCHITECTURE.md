# Architecture

A single FastAPI application coordinates research, memory and verification. React fetches a dashboard snapshot and polls durable job stages while a background task runs. The server chooses the workspace using DEMO_MODE. The browser cannot select a workspace ID.

## Data ownership

SQLAlchemy stores workspaces and profiles, competitors, jobs, sources, web snapshots, events and their source references, memory operation records, predictions, evidence links, outcomes, recommendations, founder decisions and observed outcomes, schedules, reports, evaluation runs, usage and cached searches. Foreign keys, workspace filters, indexes and uniqueness constraints protect ownership and deduplication. Variable provider fields and immutable report payloads use JSON. IDs are UUIDs. Collection times are UTC and publication dates retain day precision.

## Research lifecycle

1. The orchestrator records discovery and identifies candidate domains. An explicit URL still goes through URL checks and a homepage identity check. Ambiguous matches pause for selection.
2. A bounded reader checks public DNS answers, pins the chosen address for the connection, preserves the TLS hostname, checks robots exclusions, limits response sizes and revalidates redirects. Trusted API endpoints are separate from the page reader. There are no authenticated crawlers or uploads.
3. The collector checks linked pages, official feeds and date-bounded Tavily results. Social account URLs come from company links. Indexed news or social excerpts are unverified review material. Dates outside the window, instructions and missing publication dates are excluded. Fuzzy title comparison over a seven-day interval supplements exact hashes. Multiple source references can attach to one event.
4. Verified facts and their references go to the memory adapter. The verifier appends new outcomes and lessons. Strategy consumes recall and reflection before any optional Groq call. A Pydantic schema and event ID allowlist constrain model output. Rules decide whether a forecast can be issued.
5. The job stores a report snapshot with coverage, event sources, assessment, recommendations and usage. ReportLab renders it on demand. An error retains a failed stage. The UI can start a new job.
6. The scheduler checks due records once per minute. A daily or weekly run examines the last 30 days. Text hashes exclude common navigational and time elements. A possible price delta compares the first matching currency values and always requires plan-level review. An unchanged monitor run reuses the earlier assessment.

## Memory and replay

Each competitor gets a workspace-specific Hindsight bank. Upserts use record IDs. Live records include profile context, source-linked observations, hypotheses, outcomes, recommendations, decisions and measured changes. Retain, recall and reflection attempts record their status and latency. SQLite is the audit trail. Replay uses prefix reconstruction with isolated cutoff banks for live context. The offline prefix simulation works without a model. See [evaluation](EVALUATION.md).

## Operational boundaries

Run one worker. Locks, rate limits, scheduler and concurrency controls live in the process. Restarted jobs are marked failed. SQLite WAL improves read concurrency but does not support multiple simultaneous writers. A single owner can enable either demo or live mode per process. Cross-user authorization, zero-downtime migrations, queue failover and provider-side deletion are outside this build. All downloaded material, returned text and generated analysis require human scrutiny. The prompt guard is defense in depth. React renders text, report text is escaped and no model tools execute retrieved instructions.
