# Shramii — Voice AI Agent

A multi-agent AI system for automated home appliance repair
appointment scheduling, confirmation, cancellation, rescheduling,
and intelligent waiting-list allocation.

Developed for the Shramii AI/ML Intern Assignment.

The application uses LangGraph for agent orchestration,
LangChain and Google Gemini for structured natural language
extraction, FAISS for retrieval-augmented generation (RAG),
PostgreSQL for scheduling, MongoDB for conversation logs,
and LangSmith for observability and execution tracing.

The application uses fictional customer data and simulated
customer conversations. No real telephone calls are placed.

---

## 1. Business Problem

Home appliance repair services require coordination between
customers, technicians, appointment slots, and waiting customers.

Manual scheduling can cause:

- Unconfirmed repair appointments.
- Last-minute cancellations.
- Unused technician slots.
- Duplicate or overlapping bookings.
- Delayed service for waiting customers.
- Incorrect technician assignments.
- Increased manual coordination.

This project automates the repair appointment lifecycle using
a multi-agent AI workflow, deterministic scheduling rules,
database transactions, and intelligent waiting-list allocation.

---

## 2. Key Features

### Multi-Agent Customer Interaction

- Appointment confirmation.
- Appointment cancellation.
- Appointment rescheduling.
- English, Hindi, and Hinglish customer input.
- Simulated keypad-based customer responses.
- Natural language information extraction.
- Appliance problem identification.
- Address landmark extraction.
- Preferred appointment time extraction.
- Invalid input and no-answer handling.
- Customer opt-out management.

### Automated Booking Management

- Display available technician slots before booking.
- Filter technicians based on appliance specialization.
- Create new repair appointments.
- Rebook previously cancelled appointments.
- Confirm existing reservations.
- Cancel confirmed appointments.
- Reschedule active appointments.
- Automatically release cancelled appointment slots.
- Allocate released slots to eligible waiting customers.
- Prevent duplicate active bookings.
- Prevent overlapping customer appointments.
- Reject occupied slots even when the UI has stale availability.
- Preserve previous booking and cancellation history.

### Knowledge Base and Human Handoff

- FAQ-based question answering.
- Mock repair price-list retrieval.
- FAISS-based document retrieval.
- Answers grounded in supported knowledge-base content.
- Escalation of unsupported customer questions.
- Escalation of urgent appliance issues.
- Human handoff for incomplete or unclear information.

### Monitoring and Auditing

- LangSmith execution tracing.
- Successful execution monitoring.
- Controlled technical failure monitoring.
- Structured JSON decisions.
- PostgreSQL booking audit records.
- MongoDB conversation and decision documents.
- Execution latency tracking.

---

## 3. Technology Stack

| Technology | Purpose |
|------------|---------|
| Python | Core application development |
| Streamlit | Interactive application dashboard |
| Google Gemini | Natural language understanding |
| LangChain | Prompt orchestration and structured extraction |
| LangGraph | Multi-agent workflow orchestration |
| FAISS | Knowledge-base retrieval |
| Pydantic | Structured data validation |
| PostgreSQL | Appointment and technician scheduling |
| Supabase | Cloud PostgreSQL hosting |
| MongoDB | Conversation and decision document storage |
| MongoDB Atlas | Cloud MongoDB hosting |
| LangSmith | Agent monitoring and tracing |
| Pytest | Automated software testing |
| SQLite | Isolated local demo database |
| Git and GitHub | Version control and source hosting |

---

## 4. System Architecture

```mermaid
flowchart TD
    A[Streamlit Application] --> B[Booking Management]
    A --> C[Customer Call Simulator]

    B --> D[Check Available Slots]
    D --> E[(PostgreSQL)]
    D --> F[Create Booking]
    F --> E

    C --> G[Calling Agent]

    G -->|Confirm or Reschedule| H[Detail Agent]
    G -->|Customer Question| I[RAG Agent]
    G -->|Cancel, Invalid, No Answer, Opt-out| J[Decision Agent]

    H -->|FAQ Question| I
    H --> J

    I --> K[(FAISS Knowledge Base)]
    K --> I
    I --> J

    H -. Structured Extraction .-> L[Gemini and LangChain]

    J --> E
    J -->|Escalation Required| M[Human Handoff]
    J -->|No Escalation| N[Persist Agent]

    M --> N
    N --> O[(MongoDB Conversation Logs)]

    G -. Tracing .-> P[LangSmith]
    H -. Tracing .-> P
    I -. Tracing .-> P
    J -. Tracing .-> P
    N -. Tracing .-> P
```

LangGraph controls the conversation workflow and conditional
routing. Scheduling operations are performed by deterministic
Python logic and database transactions rather than by
LLM-generated SQL.

---

## 5. Agent Responsibilities

### Calling Agent

The Calling Agent simulates the initial customer interaction.

Customer choices:

| Input | Action |
|-------|--------|
| 1 | Confirm appointment |
| 2 | Cancel appointment |
| 3 | Reschedule appointment |
| Other numeric input | Invalid option |
| Blank input | No answer |
| Free text | Natural language intent extraction |

The Calling Agent also checks customer opt-out status before
allowing outbound call simulation.

### Detail Agent

The Detail Agent collects and extracts:

- Appliance problem.
- Address landmark.
- Exact preferred appointment time.
- Customer intent.
- Urgency indicators.
- Optional customer questions.

Gemini and LangChain extract structured information using
a validated Pydantic schema when LLM mode is enabled.

### RAG Agent

The RAG Agent retrieves relevant information from the local
FAQ and mock price list.

It uses LangChain Document objects and a FAISS vector index.

Unsupported questions are escalated rather than answered using
invented service prices or policies.

### Decision Agent

The Decision Agent applies deterministic scheduling rules.

Possible actions include:

- Confirm a repair appointment.
- Cancel an appointment.
- Reschedule an appointment.
- Preserve a pending reservation.
- Reject an unavailable slot.
- Suggest compatible alternative slots.
- Allocate released slots to eligible waiting customers.
- Initiate human handoff.

### Human Handoff

The Human Handoff node identifies requests requiring manual
support, including urgent issues, missing details, and questions
not supported by the knowledge base.

### Persist Agent

The Persist node stores the conversation transcript,
structured details, scheduling decision, and handoff metadata
in MongoDB.

---

## 6. Automated Booking Lifecycle

The booking system allows customers to check available
technician slots before making a reservation.

```mermaid
flowchart TD
    A[Select Customer and Appliance]
    A --> B[Check Compatible Available Slots]
    B --> C{Slot Available?}

    C -->|No| D[Choose Another Slot]
    D --> B

    C -->|Yes| E[Reserve Appointment]
    E --> F[BOOKED]
    F --> G[Customer Confirmation]
    G --> H[CONFIRMED]

    H --> I{Customer Cancels Later?}

    I -->|No| J[Keep Confirmed Reservation]
    I -->|Yes| K[CANCELLED]

    K --> L[Automatically Release Slot]
    L --> M{Eligible Waiting Customer?}

    M -->|Yes| N[Allocate Slot by Priority and Compatibility]
    M -->|No| O[Return Slot to Available Inventory]

    K --> P[Original Cancellation History Preserved]
    P --> Q[Customer Can Create a New Booking]
```

### Example Scenario

1. Arun Kumar selects a washing-machine repair appointment.
2. The system displays compatible available technician slots.
3. Arun reserves a slot at 3:00 PM.
4. The appointment is created with BOOKED status.
5. Arun confirms the appointment.
6. The appointment changes to CONFIRMED.
7. Arun later cancels due to personal commitments.
8. The system automatically releases the reserved slot.
9. If an eligible waiting customer exists, the slot is allocated
   according to priority and compatibility.
10. Otherwise, the slot becomes available for another booking.
11. Arun can create a new appointment without modifying the
    cancelled appointment history.

No manual SQL reset is required for normal booking,
cancellation, or rebooking operations.

---

## 7. Scheduling Rules

The scheduling system validates:

- Technician availability.
- Appliance specialization.
- Requested appointment date.
- Exact requested time.
- Existing slot reservations.
- Duplicate active customer bookings.
- Overlapping customer appointments.
- Customer opt-out status.
- Waiting-list eligibility.
- Waiting-list priority.
- Preferred appointment period.

Availability is checked again during reservation to prevent
stale UI information from creating duplicate bookings.

Cancellation and active-appointment rescheduling can release
a previously reserved slot.

Waiting-list allocation is performed within the scheduling
transaction when an eligible customer is found.

A cancelled appointment remains cancelled. Rebooking creates
a new booking ID to preserve the original appointment history.

---

## 8. Database Architecture

### PostgreSQL

PostgreSQL acts as the system of record for structured
appointment and scheduling data.

| Table | Purpose |
|-------|---------|
| customers | Mock customer information |
| technicians | Technician information and specialization |
| technician_slots | Available technician time slots |
| visits | Customer repair appointments |
| waiting_list | Customers waiting for a repair slot |
| call_responses | Customer responses and audit events |
| final_schedule | Confirmed, rescheduled, and allocated visits |

Foreign keys and unique slot constraints protect referential
integrity and prevent duplicate slot reservations.

All technician slots are fixed one-hour, non-overlapping slots.

PostgreSQL transaction-scoped advisory locking serializes
scheduling operations across processes.

Pending cases retain their reservation until a scheduling
decision releases or updates it.

Only confirmed, rescheduled, or wait-list allocated visits
are included in the final schedule.

### MongoDB

MongoDB stores flexible and semi-structured information.

Database:

    voice_ai

Collection:

    call_logs

Stored information includes:

- Run ID.
- Visit ID.
- Conversation transcript.
- Extracted customer details.
- Agent execution path.
- Scheduling status.
- Decision reason.
- RAG response.
- Human handoff information.
- Alternative slots.
- Waiting-list allocation.
- Creation timestamp.

Example human-handoff query:

```javascript
db.call_logs.find({
    human_handoff: true
})
```

### Database Consistency

PostgreSQL and MongoDB do not participate in a distributed
transaction.

A MongoDB logging failure can occur after a successful SQL
commit. A production implementation could use an outbox,
retry mechanism, and reconciliation workflow to improve
cross-database consistency.

---

## 9. Initial Mock Dataset

The application starts with fictional data.

| Dataset | Quantity |
|---------|----------|
| Mock customers | 14 |
| Original pre-booked repair visits | 10 |
| Technicians | 3 |
| Waiting customers | 4 |
| Fixed one-hour slots per technician | 6 |
| Total initial technician slots | 18 |

The schedule date uses tomorrow's date in the Asia/Kolkata
timezone.

Additional bookings may increase the number of visit records.

No real customer or telephone information is used.

---

## 10. Project Structure

```text
Voice_AI_Agent/
│
├── .streamlit/
│   ├── config.toml
│   └── secrets.toml.example
│
├── data/
│   ├── faq.json
│   ├── price_list.json
│   └── fine_tuning.jsonl
│
├── database/
│   ├── schema.sql
│   ├── schedule.sql
│   └── mongo_queries.js
│
├── docs/
│   ├── actual_langgraph_flow.mmd
│   ├── agent_flow.md
│   ├── demo_script.md
│   ├── integration_design.dot
│   ├── integration_design.md
│   ├── integration_design.svg
│   ├── local_test_report.txt
│   └── tested_versions.txt
│
├── tests/
│   ├── test_workflow.py
│   └── test_booking_management.py
│
├── voice_ai/
│   ├── booking.py
│   ├── booking_ui.py
│   ├── language.py
│   ├── rag.py
│   ├── store.py
│   ├── tracing.py
│   └── workflow.py
│
├── .env.example
├── .gitignore
├── app.py
├── docker-compose.yml
├── requirements.txt
├── requirements-dev.txt
├── run_batch.py
├── run_tests.py
├── trace_demo.py
└── README.md
```

Additional configuration and diagnostic modules are included
in the voice_ai package.

---

## 11. Installation and Setup

### Prerequisites

- Python 3.12 recommended.
- Git.
- VS Code or another Python development environment.
- PostgreSQL or Supabase for live mode.
- MongoDB or MongoDB Atlas for live mode.
- Google Gemini API key for live LLM extraction.
- LangSmith API key for cloud tracing.

### Step 1: Clone the Repository

```powershell
git clone https://github.com/Madhan522/Voice_AI_Agent.git
cd Voice_AI_Agent
```

### Step 2: Create a Virtual Environment

```powershell
python -m venv .venv
```

### Step 3: Activate the Virtual Environment

```powershell
.\.venv\Scripts\Activate.ps1
```

### Step 4: Install Dependencies

```powershell
python -m pip install -r requirements-dev.txt
```

### Step 5: Create the Environment File

For a new installation:

```powershell
Copy-Item .env.example .env
```

Do not overwrite an existing working .env configuration.

### Step 6: Start the Application

```powershell
python -X utf8 -m streamlit run app.py
```

Open:

http://localhost:8501

---

## 12. Demo Mode

The application supports a local demonstration mode.

Configure:

```env
APP_MODE=demo
USE_LLM=false
LANGSMITH_TRACING=false
```

Demo mode uses:

- Real LangGraph orchestration.
- Deterministic English, Hindi, and Hinglish extraction.
- Real FAISS retrieval.
- An isolated SQLite database.
- In-memory MongoDB-style conversation documents.

No external databases or API keys are required for demo mode.

The local database substitutes are intended for development
and testing, not as evidence of live cloud database integration.

Demo state resets according to the application's session
and reset behavior.

---

## 13. Live Mode

For the complete cloud-integrated application, configure
the .env file with your own credentials.

```env
APP_MODE=live
USE_LLM=true

GOOGLE_API_KEY=YOUR_GOOGLE_API_KEY
GEMINI_MODEL=YOUR_AVAILABLE_GEMINI_MODEL_ID

DATABASE_URL=YOUR_POSTGRESQL_CONNECTION_STRING

MONGODB_URI=YOUR_MONGODB_CONNECTION_STRING
MONGODB_DATABASE=voice_ai

LANGSMITH_TRACING=true
LANGSMITH_API_KEY=YOUR_LANGSMITH_API_KEY
LANGSMITH_ENDPOINT=https://aws.api.smith.langchain.com
LANGSMITH_PROJECT=voice-ai-agent
```

Use the LangSmith endpoint appropriate to your account.

For accounts requiring agent/environment addressing, configure
the optional variables described in .env.example.

### PostgreSQL Configuration

Create a PostgreSQL database or use an existing Supabase
or compatible cloud database.

Use a direct connection or compatible session pooler
with appropriate TLS settings.

For local Docker-based database services:

```powershell
docker compose up -d
```

Use the configured database connection details.

The application initializes the SQL schema and
date-qualified mock seed records.

### MongoDB Configuration

Use MongoDB Community or MongoDB Atlas.

Configure the database name as:

    voice_ai

The application uses the call_logs collection for
conversation and scheduling decision documents.

Configure MongoDB Atlas network access and database user
permissions appropriately.

### Google Gemini Configuration

Generate an API key:

https://aistudio.google.com/apikey

Select a Gemini model available to your account that
supports the structured output used by the application.

### LangSmith Configuration

Create an account and API key:

https://smith.langchain.com/

Configure tracing using the corresponding account endpoint
and project or agent environment.

Never commit actual API keys, database passwords,
.env files, or deployment secrets to GitHub.

---

## 14. Startup Diagnostics

To verify application initialization:

```powershell
python -X utf8 -m voice_ai.debug_startup
```

The startup diagnostic checks:

1. Configuration.
2. PostgreSQL initialization.
3. MongoDB initialization.
4. LangChain initialization.
5. RAG and FAISS initialization.
6. LangGraph workflow initialization.

Successful initialization does not independently guarantee
Gemini response availability or LangSmith trace delivery.

Those services should also be verified through actual
agent executions.

---

## 15. Application Dashboard

The Streamlit application provides the following sections:

| Page | Description |
|------|-------------|
| Dashboard | Appointment and scheduling overview |
| Booking Management | Available slots, booking, rebooking, and cancellation |
| Call Simulator | Customer interaction simulation |
| Technician Schedule | Technician slot and appointment details |
| Knowledge Base | FAQ and mock pricing information |
| Human Handoff | Escalated customer requests |
| Test Cases | Assignment scenario testing |
| Agent Monitoring | Conversation documents and execution monitoring |

---

## 16. RAG Implementation

The knowledge base contains authored FAQ records and mock
service price data.

The retrieval pipeline uses:

1. LangChain Document objects.
2. A lightweight hashed lexical embedding.
3. FAISS vector indexing.
4. Relevant document retrieval.
5. Supported-topic validation.
6. Grounded response generation.

The lexical embedding is intentionally lightweight and
network-free for the small bilingual corpus.

It is not a pretrained neural semantic embedding model.

The system avoids inventing unsupported repair prices.
Unsupported questions are escalated for human review.

---

## 17. LangSmith Monitoring

LangSmith provides execution visibility for the multi-agent
workflow.

Monitoring information includes:

- Agent execution path.
- Input and output data.
- Execution status.
- Node-level execution details.
- LLM requests.
- Execution latency.
- Technical failures.

Both successful traces and controlled technical failure
traces are supported.

To generate demonstration traces:

```powershell
python -X utf8 trace_demo.py
```

The script uses isolated data to generate a successful
execution and a controlled technical failure.

Actual trace links must be obtained from LangSmith after
executing the workflow.

Human handoff is a valid business outcome and is not
automatically considered a technical execution failure.

---

## 18. Automated Testing

The application was validated using 23 automated pytest
test cases.

### Test Results

| Test Suite | Passed | Failed |
|------------|--------|--------|
| Assignment workflow scenarios | 8 | 0 |
| Supplementary workflow tests | 6 | 0 |
| Booking management tests | 9 | 0 |
| Total | 23 | 0 |

Test pass rate: 100%

Observed local execution time: 1.81 seconds

Warnings: 1 dependency deprecation warning.

The tests validate isolated workflow and scheduling behavior.
They do not represent production load testing or continuous
cloud service availability.

### Booking Management Test Coverage

- Cancellation without a waiting customer releases the slot.
- Confirmation, cancellation, automatic allocation, and rebooking.
- Overlapping customer appointment rejection.
- Duplicate active booking rejection.
- Incompatible technician rejection.
- Occupied slot rejection with stale UI information.
- Compatible free-slot filtering.
- Outbound booking opt-out enforcement.
- Waiting-list update and booking audit event creation.

### Execute All Tests

```powershell
python -X utf8 -m pytest tests -v
```

### Execute Workflow Tests

```powershell
python -X utf8 -m pytest tests/test_workflow.py -v
```

### Execute Booking Management Tests

```powershell
python -X utf8 -m pytest tests/test_booking_management.py -v
```

### Additional Scenario Scripts

```powershell
python -X utf8 run_tests.py
```

```powershell
python -X utf8 run_batch.py
```

The run_tests.py script generates test_results.json and can
use the configured LLM when enabled.

The run_batch.py script simulates the ten original visits.

Review the configured application mode before running scripts
against persistent cloud databases.

---

## 19. Fine-Tuning Dataset

The project includes ten JSONL training examples in:

    data/fine_tuning.jsonl

The examples illustrate supported customer intents and
structured extraction scenarios.

Actual model fine-tuning was not performed.

The application relies on prompt-based structured extraction,
deterministic rules, and retrieval-augmented generation.

---

## 20. Security and Privacy

The project uses mock customer information.

Security measures and design decisions include:

- Environment variables for credentials.
- Git exclusion of .env and deployment secret files.
- Example configuration files without real credentials.
- Parameterized database operations.
- Deterministic scheduling rules.
- Structured data validation.
- Customer opt-out enforcement.
- Preservation of booking and cancellation history.

No real telephone numbers or real customer data are included.

For production use, additional authentication, authorization,
least-privilege database access, rate limits, monitoring,
and telephony consent controls would be required.

---

## 21. Streamlit Cloud Deployment

The project can be configured for Streamlit Community Cloud.

1. Open https://share.streamlit.io/.
2. Select the GitHub repository.
3. Select the main branch.
4. Select app.py as the application entry point.
5. Configure a compatible Python version.
6. Add deployment secrets using the provided example template.
7. Deploy and test each application page.

Cloud deployment requires reachable database endpoints if
live mode is enabled.

A cloud application cannot connect to databases running on
the development computer through localhost.

For public demonstrations, prefer demo mode or restrict
access to the live mock database and external API usage.

Deployment is optional and must be independently verified
after configuration.

---

## 22. Implementation Decisions and Limitations

- LangGraph provides real conditional agent orchestration.
- Gemini performs structured language extraction when enabled.
- Scheduling decisions are controlled by deterministic logic,
  not by the LLM.
- FAISS uses lightweight lexical embeddings rather than
  neural semantic embeddings.
- No-answer and invalid-input cases retain their reservations.
- Opt-out blocks subsequent outbound calls without
  implicitly cancelling a confirmed appointment.
- Cancelled visits preserve their historical records.
- Rebooking creates a new visit ID.
- PostgreSQL and MongoDB do not use a distributed transaction.
- Cloud API response times and availability may vary.
- The application is a text and keypad-based call simulation.
- Real telephony, speech-to-text, text-to-speech, and
  production customer authentication are not implemented.

Potential future enhancements include:

- Real telephone integration.
- Speech-to-text and text-to-speech.
- Production authentication and authorization.
- Appointment notification services.
- Database connection resilience.
- Distributed logging consistency.
- Improved retrieval embeddings.
- Production load testing.

---

## 23. Assignment Submission

The repository contains:

- Multi-agent Voice AI Agent implementation.
- LangGraph conditional routing.
- LangChain structured extraction.
- RAG and FAISS knowledge base.
- PostgreSQL schema and scheduling queries.
- MongoDB example queries.
- Automated booking management.
- Twenty-three automated test cases.
- Ten JSONL training examples.
- Agent flow and integration design documents.
- Demonstration scripts.
- Environment configuration templates.

Additional submission evidence includes actual successful
and failed LangSmith traces, live database screenshots,
and a three-minute demonstration video.

---

## 24. Author

**Madhan S**

B.Tech Artificial Intelligence (2023–2027)

SRM Institute of Science and Technology

GitHub:

https://github.com/Madhan522

Project Repository:

https://github.com/Madhan522/Voice_AI_Agent

---

## 25. Project Status

The core application and automated booking management
functionality have been implemented.

All 23 automated tests passed on the local development
environment.

Live PostgreSQL and MongoDB connectivity, actual Gemini/LangChain
executions, and LangSmith successful and failed traces were
demonstrated during development.

External service availability, replacement credentials,
and optional cloud deployment must be verified in the
intended runtime environment.

This project is an educational implementation developed
for the Shramii AI/ML Intern Assignment, not a production
telephony service.