# Evaluation protocol

Select Historical Replay → March → Compare memory. Both sides use identical competitor, current observations, month cutoff and deterministic policy. No generative model calls are made by the replay policy. Each arm maintains its own forecast ledger for scoring. Only the enabled arm can use earlier evidence and lessons for its next decision.

The demo recomputes the history prefix from dated synthetic records. In live mode both publication and collection must be within the cutoff. The server writes earlier observations and simulated outcomes to a cutoff-specific Hindsight bank. Without returned context the decision uses current observations only. Failed providers, zero operations and unknown prices are distinguished. Elapsed time includes replay through the selected month.

## Decision policy

The initial rehearsal policy permits one hiring, beta or pricing signal. After a missed prediction it requires two distinct types in three calendar months including beta or pricing evidence. Live mode starts at two types and two distinct URLs and can require three types after a recalled mistake. A current signal is required. Public release or contrary evidence takes precedence. In live mode a loosely related announcement is flagged for human review. Absence of a launch by expiry leaves the result unresolved. Manual verification appends an outcome. Revisions preserve the original issue and deadline.

## Definitions

| Measure | Calculation |
| --- | --- |
| Total | Issued hypotheses, excluding abstentions |
| Resolved | Confirmed plus partially confirmed plus incorrect |
| Precision among resolved | Fully confirmed divided by resolved |
| Resolution rate | Resolved divided by total issued |
| Unresolved | Expired or reviewed without decisive evidence |
| Pending | Open forecasts awaiting evidence |
| Review | Contradictory or uncertain evidence requiring a human |
| Missed launches | Verified launch events without a linked confirmation |
| Average detection lead | Mean days from forecast issue to confirming publication among full confirmations |
| Outcome change | Updated minus baseline, divided by the absolute baseline. A zero baseline gives an unknown percentage. |

Ratios with an empty denominator display a dash. Precision is an observed proportion, never a forecast probability. No causal claim follows from a change in a founder metric.

## Reproduced through June 2026

The original synthetic fixtures yield the following results. Adding manual observations can change them.

| Company | Memory | Issued | Confirmed | Incorrect | Unresolved | Pending | Precision | Resolution |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| CyberNova | Off | 4 | 1 | 1 | 2 | 0 | 50% | 50% |
| CyberNova | On | 3 | 1 | 1 | 1 | 0 | 50% | 66.7% |
| VelaGate | Off | 4 | 1 | 1 | 2 | 0 | 50% | 50% |
| VelaGate | On | 3 | 1 | 1 | 1 | 0 | 50% | 66.7% |
| QuillPeak | Off | 4 | 0 | 1 | 2 | 1 | 0% | 25% |
| QuillPeak | On | 4 | 0 | 1 | 2 | 1 | 0% | 25% |

The policy avoided two unsupported predictions across three cases. Precision stayed unchanged. QuillPeak had no improvement. These examples demonstrate a decision rule on constructed cases. They cannot establish real-world accuracy or a performance benefit from the Hindsight service. The automated suite also exercises conflicting evidence, missing outcomes and future cutoffs. For external evaluation, pre-register deadlines and criteria, anonymize companies where practical and report all cases.
