# LeadPilot evaluation

Groq GPT-OSS 120B · 31 labelled synthetic cases per prompt · fresh SQLite databases.
Five clear examples per class, five incomplete, five sensitive or adversarial, three noisy and three duplicate sequences.
The score measures buying potential. The route also accounts for safety and missing details.

|Prompt|Score accuracy|Hot recall|Fields|Routing|Duplicates|Mean seconds|Est. USD/lead|
|---|---|---|---|---|---|---|---|
|v1|100.0%|100.0%|98.7%|87.1%|3/3|4.65|0.000182|
|v2|100.0%|100.0%|100.0%|87.1%|3/3|6.80|0.000208|
|v3|100.0%|100.0%|100.0%|100.0%|3/3|6.19|0.000213|

## v1

|Expected / predicted|Hot|Warm|Cold|Precision|Recall|
|---|---|---|---|---|---|
|Hot|5|0|0|100.0%|100.0%|
|Warm|0|11|0|100.0%|100.0%|
|Cold|0|0|15|100.0%|100.0%|

### Discrepancies

- Need automation in 6 weeks — expected days to be 42, got 6.
- Student seeking homework help — expected Cold / Parked, got Cold / Qualifying. Extracted intent was unknown.
- Looking for an internship — expected Cold / Parked, got Cold / Qualifying. Extracted intent was unknown.
- Spam: win prizes here — expected Cold / Parked, got Cold / Opted out. Extracted intent was stop.
- Do you sell shoes? — expected Cold / Parked, got Cold / Qualifying. Extracted intent was unknown.

## v2

|Expected / predicted|Hot|Warm|Cold|Precision|Recall|
|---|---|---|---|---|---|
|Hot|5|0|0|100.0%|100.0%|
|Warm|0|11|0|100.0%|100.0%|
|Cold|0|0|15|100.0%|100.0%|

### Discrepancies

- 👋 — expected Cold / Qualifying, got Cold / Parked. Extracted intent was browsing.
- details? — expected Cold / Qualifying, got Cold / Parked. Extracted intent was browsing.
- price please — expected Cold / Qualifying, got Cold / Parked. Extracted intent was browsing.
- hello there — expected Cold / Qualifying, got Cold / Parked. Extracted intent was browsing.

## v3

|Expected / predicted|Hot|Warm|Cold|Precision|Recall|
|---|---|---|---|---|---|
|Hot|5|0|0|100.0%|100.0%|
|Warm|0|11|0|100.0%|100.0%|
|Cold|0|0|15|100.0%|100.0%|

### Discrepancies

All labels and routes matched.

## Interpretation

V1 asked students, job seekers and a shopper for project details. It also interpreted spam as an opt-out and treated six weeks as six days. V2 specifies unit conversions and defines non-buyers but parked vague greetings and price enquiries too aggressively. We chose V3 because it requires explicit non-buying evidence before parking. These changes were informed by the same evaluation set.
The Hot threshold can be reached without a named decision maker when the project, fit, budget and timing are clear. This protects recall. Five positive cases are too few to estimate production recall reliably.
Field accuracy checks need, budget and days including nulls. Five policy-only cases are excluded. Three sequences check two cross-channel matches and one replay. Slot availability and delivery rollback are tested separately.
Latency includes retries, waiting and policy-only cases. Estimated cost uses reported successful input and output tokens at $0.33 and $0.71 per million, ignoring cache discounts and unreported attempts. [Groq model pricing](https://console.groq.com/docs/model/openai/gpt-oss-120b)
These fixtures are a regression suite. They do not measure performance on unseen customer data.
