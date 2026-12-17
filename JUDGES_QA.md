# Judges’ questions

**What changes when memory is enabled?**

In March the earlier explicitly incorrect hiring forecast raises the threshold. A beta or pricing signal must corroborate hiring before a new synthetic forecast. Inspect the exact rule in backend/app/forecasting.py. The control can keep a scoring log but cannot consult earlier outcomes while deciding.

**What does Hindsight contribute if SQL already holds the records?**

SQL keeps dates, event IDs, original predictions and corrections auditable. In live mode Hindsight retrieves contextual lessons and generates reflection text. Returned facts can tighten the policy and inform the Groq analysis. The SDK contract test substitutes a past miss and observes a changed decision. A live service result remains unverified here.

**Do you have evidence that precision improves?**

No. CyberNova’s precision remains at 50% in the six-month example. The memory-enabled policy makes one fewer unsupported prediction. QuillPeak shows no improvement on either measure. We would need larger independently labeled cases and frozen criteria for performance claims.

**How do you prevent hindsight bias?**

The replay rebuilds the dated prefix and evaluates pending predictions in order. Live snapshots also require the reference to have been collected by the selected date. The evolving production bank and future outcomes are not replay inputs. The decision rule is deterministic. Historical replay of a newly researched live company can therefore have empty months.

**What makes a source verified?**

The collector requires an accessible company-controlled page or linked official feed with an explicit valid date. Founders can also attest to a source. Search excerpts remain review candidates. This classification records provenance and cannot independently establish the truth of every statement.

**What happens when research fails?**

Discovery can return candidate sites. Restricted sources remain marked. Unavailable months have a precise empty state. Conflicting outcomes require review. An unsupported forecast can expire unresolved. The app never fills live coverage gaps with demo events.

**How much does one report cost?**

Settings shows calls, reported credits, model tokens, Hindsight operations, cache hits, job duration and estimates. Prices are editable on the server. Unknown consumption or missing rate inputs produce an unknown estimate. The projection extrapolates usage so far this month.

**What is the business impact?**

A founder can delay a reaction to weak evidence, test an offer and record outcomes with confounders. The business simulator computes arithmetic in Python under explicit assumptions. Qualitative interpretation is separate.

**What was built for Band?**

A rehearsal checklist is provided. The Band command-line version was checked. A Desktop workflow has not been verified. Show a real session only after completing it. No messages were sent.

**Is it ready for public multi-tenant operation?**

No. It is a local single-owner MVP. Add authentication, tenant isolation, secret management, durable workers, database migrations and independent security review before public access.
