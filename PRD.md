# LeadPilot product brief

## Problem and users

A small technology-services team receives project requests through Instagram and its website. Copying messages by hand delays responses and creates duplicate records. Sales representatives need one history, visible reasons for urgency and a clear queue of exceptions. A sales lead needs to see whether the team misses qualified buyers.

## Customer journey

A customer describes a project in English or Hinglish. The workflow identifies shared contacts, extracts project details and asks for missing information. A qualified buyer can choose an available consultation time. An interested visitor gets a relevant question. A non-buyer is parked. The customer can opt out at any point.

The representative sees source, extracted evidence, score, confidence, owner and conversation in the inbox. A sensitive message or unreliable classification assigns the enquiry to Sales and suppresses further automation. The representative checks the conversation and follows up manually outside the demo. A repeated webhook returns the existing outcome.

## Success criteria

| Measure | Initial target | How to measure |
|---|---|---|
| Hot recall | At least 90% | Correctly identified Hot cases divided by all labelled Hot cases |
| Routing correctness | At least 95% | Expected routes matched in the evaluation |
| Duplicate delivery | Zero | Count extra sends across replay sequences |
| Speed to first action | Median under 30 seconds | Measure elapsed time from receipt to the logged decision |
| Handover acceptance | 90% within one business hour | Future sales acknowledgement timestamps divided by review assignments |

The last measure requires operational feedback. The simulated inbox only records assignment. Use the evaluation report for measured results.

## Risks and boundaries

False negatives can cost sales, so the rubric accepts urgent funded projects without a named approver. A shared contact can merge unrelated people, so conflicting contacts require review. Untrusted text can contain instructions, so scoring and template selection stay in code. Provider errors trigger bounded retries and a human fallback. Calendar reservations and message sends are simulated to keep the demonstration reproducible. Production rollout would require verified identities, access control, an authenticated calendar and delivery receipts.

