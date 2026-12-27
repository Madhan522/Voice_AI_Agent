# One-page integration design — existing repair booking platform

**Scope:** Proposed production integration, not implemented in the Streamlit simulation.

```mermaid
flowchart LR
  B[Booking platform] -->|GET tomorrow's visits| A[Integration API]
  A --> G[LangGraph: calling / details / decision]
  G --> H[Human review queue]
  T[Opt-in telephony service] <-->|Call events and signed webhooks| A
  G <-->|Transactional booking operations| P[(PostgreSQL)]
  G --> M[(MongoDB conversation and decision logs)]
  G -->|Traces| L[LangSmith]
  G -->|Booking update event| B
  G <-->|Grounded FAQ retrieval| R[FAISS + FAQ / prices]
```

| API / webhook | Contract |
|---|---|
| GET /visits?date=YYYY-MM-DD | Return reserved appointments and customer consent flags. |
| POST /confirmation-jobs | Initiate calls for eligible visits; idempotency key per visit and campaign. |
| POST /webhooks/call-events | Verify provider signature; accept answered, DTMF, recording/transcript and no-answer events; deduplicate provider event ID. |
| PATCH /visits/{visit_id} | Confirm or reschedule using a transaction; release/allocate slots atomically. |
| GET /technicians/slots?date=... | Return free compatible slots. |
| POST /handoffs | Create review case with run ID, transcript and one-line reason. |
| Booking update webhook | Publish confirmed/cancelled/rescheduled event after commit via transactional outbox. |

**Tables:** customers, technicians, technician_slots, visits, waiting_list, call_responses, final_schedule. MongoDB call_logs includes transcript, JSON, reason, handoff flag and run ID.

**Failure handling:** bounded retries for provider/network failures with exponential backoff; no retries for do-not-call; persistent queue/outbox for retries; deduplicate events with unique idempotency keys; use locks and unique constraints for slots; keep booking reserved if response is ambiguous; escalate urgent/unknown cases; alert on repeated failures; reconcile missing Mongo logs against PostgreSQL response records. Store credentials in secret manager; use TLS, scoped service accounts, consent and data retention policies. The provided simulation has atomic SQL mutations and logs, but no production outbox or webhook server.
