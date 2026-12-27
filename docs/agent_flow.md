# Agent workflow
```mermaid
flowchart TD
  S([Start]) --> C[Calling Agent]
  C -->|Confirm or reschedule| D[Detail Agent: LangChain structured JSON]
  C -->|Question| R[RAG: FAQ and price list]
  C -->|Cancel, invalid, no answer, opt-out| E[Decision Agent]
  D -->|FAQ question| R
  D -->|Details / changed intent / urgency| E
  R -->|Evidence or unresolved flag| E
  E -->|Urgent / unclear / unsupported| H[Human handoff]
  E -->|Routine outcome| P[Persist transcript and decision]
  H --> P
  P --> X([End])
```
LangGraph wraps nodes, shared state and conditional edges. Decision Agent reads/writes PostgreSQL; MongoDB stores each conversation and structured output. LangSmith traces graph execution. The demo uses text replies and synthetic data.
