# API reference

The [interactive contract](http://127.0.0.1:8000/docs) and [OpenAPI JSON](http://127.0.0.1:8000/openapi.json) are generated from the running FastAPI server. All routes below are under /api. Write operations require application/json. IDs belong to the active workspace. Dates are YYYY-MM-DD. Datetimes are UTC. The default localhost request budget is 180 per client per minute.

| Method | Path | Purpose |
| --- | --- | --- |
| GET | /health, /integrations/status, /dashboard | Process health, mode and UI snapshot |
| GET, POST, PUT | /company | Read or replace the founder profile |
| POST, GET | /competitors | Register or list competitors |
| GET | /competitors/{id} | Inspect one competitor |
| POST | /research/start | Start a background job |
| GET | /research/{id}/status, /research/{id}/results | Read stages, candidates, failures or a completed snapshot |
| GET | /events, /timeline, /sources | Filter by company_id. Events and timeline accept start and end. |
| POST | /events | Attach a permitted source with title, url, excerpt, published, company_id and verified |
| POST | /monitor/run, /monitor/schedule | Check now or set Daily, Weekly or Paused cadence |
| GET | /monitor/history | Inspect schedules, changes and run errors |
| GET | /forecasts, /recommendations | Read saved assessments and suggestions |
| POST | /forecasts/generate, /recommendations/generate | Run a fresh joint assessment with company_id |
| POST | /forecasts/{id}/verify | Append status, event_ids and reason. Evidence must be verified, in-window and from the same competitor. |
| GET | /memory/status, /memory/history | Inspect provider state and operation logs |
| POST | /memory/recall, /memory/reflect | Submit company_id and query |
| GET, POST | /decisions | Inspect decisions with outcomes or save a recommendation decision |
| POST | /outcomes | Save observed metrics, date, feedback and external factors |
| POST | /replay/start, /replay/advance | Reconstruct a cutoff from company_id, one-based month and memory |
| POST, GET | /evaluation/compare, /evaluation/results | Execute both policies or read recent saved comparisons |
| POST | /chat, /scenario | Ask an evidence question or calculate a financial illustration |
| GET | /reports, /reports/{id}/json, /reports/{id}/pdf | List snapshots or export by report ID |
| GET | /usage | Inspect provider consumption, estimates, monthly projection and job durations |
| POST | /demo/reset | Recreate demo rows only, with explicit confirm=true |

## Example in PowerShell

~~~powershell
$base = 'http://127.0.0.1:8000/api'
$spec = @{ name='CyberNova'; duration='6m' } | ConvertTo-Json
$job = Invoke-RestMethod -Method Post -Uri "$base/research/start" -ContentType 'application/json' -Body $spec
do {
    Start-Sleep -Milliseconds 750
    $run = Invoke-RestMethod -Uri "$base/research/$($job.id)/status"
} while ($run.status -in 'Running','Queued')
if ($run.status -eq 'Completed') {
    $report = Invoke-RestMethod -Uri "$base/reports/$($run.report_id)/json"
    $report.timeline
}
~~~

For Select company, review candidates and resubmit the selected website. A failed job includes an error. The request validators return 422, access controls use 403 or 404, incomplete or conflicting operations use 409, large requests use 413, invalid media types use 415 and throttling uses 429. Use a private network. No account authentication is built in.
