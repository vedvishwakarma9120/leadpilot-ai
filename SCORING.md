# Scoring rubric

The team sells websites, mobile apps and workflow automation. Each signal contributes once. Missing evidence earns zero.

| Signal | Points | Rationale |
|---|---:|---|
| Supported service | 3 | The team must be able to deliver the work. |
| Explicit project request | 2 | Buying intent distinguishes a project from a casual mention. |
| Positive budget | 2 | A stated amount supports a concrete scope discussion. |
| Deadline within 30 days | 2 | Urgent requests benefit from fast scheduling. |
| Decision authority | 1 | Direct access can shorten approval cycles. |

**Hot, 8–10.** Offer a consultation. A buyer with fit, intent, budget and urgency reaches 9 even if authority is unknown. This protects Hot recall.

**Warm, 4–7.** Ask about the missing budget, timeline or priority using the extracted service.

**Cold, 0–3.** Park non-buyers. Browsing, spam and unrelated requests override points. For incomplete enquiries, keep the provisional score and ask up to two targeted questions.

**Confidence.** Estimate label reliability from the original V3 synthetic results using (correct + 1) / (cases + 2). Project requests with a known service and budget or deadline scored 16/16, giving 94.4% after smoothing. Explicit non-buyers scored 5/5, giving 85.7%. Missing evidence starts at 50%. After clarification, confidence below 65% triggers review. These small groups were also used to tune prompts, so the estimates need validation on independent leads. Confidence measures classification reliability, not purchase likelihood.

**Policy.** Opt-out suppresses messages. Complaints, legal threats, abuse and requests for a person go to Sales. Recognized manipulation cannot increase an existing score. A failed extraction goes to Sales even when an earlier score was Hot. Outgoing templates cannot quote prices or promise an unverified calendar slot.

