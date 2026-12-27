"""Streamlit application for the Voice AI Agent."""

import json
import streamlit as st

from voice_ai.config import Settings
from voice_ai.store import Store, Logs
from voice_ai.language import Language
from voice_ai.rag import Knowledge
from voice_ai.workflow import build_graph, run, MENU, ASK
from voice_ai.scenarios import CASES, execute_case


# ==================================================
# 1. STREAMLIT PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="Voice AI Agent",
    page_icon="🎧",
    layout="wide"
)

st.title("Voice AI Agent")

st.caption(
    "Shramii · Home appliance repair scheduling · "
    "Mock customer data only"
)


# ==================================================
# 2. INITIALIZE SERVICES
# ==================================================

def services():

    settings = Settings.load()

    # PostgreSQL or local demo database

    store = Store(
        settings.database_url
        if settings.mode == "live"
        else ""
    )

    # MongoDB or local demo logs

    logs = Logs(
        settings.mongodb_uri
        if settings.mode == "live"
        else "",
        settings.mongodb_database
    )

    # LangChain language model

    language = Language(
        settings.use_llm,
        settings.gemini_model
    )

    # RAG knowledge base

    kb = Knowledge(language.model)

    # LangGraph workflow

    graph = build_graph(
        store,
        logs,
        language,
        kb
    )

    return settings, store, logs, language, kb, graph


# ==================================================
# 3. SESSION INITIALIZATION
# ==================================================

try:

    if "services" not in st.session_state:

        st.session_state.services = services()

    settings, store, logs, language, kb, graph = (
        st.session_state.services
    )

except Exception as e:

    st.error(
        "Configuration or connection failed. "
        "Check your environment variables and database connectivity."
    )

    st.caption(type(e).__name__)

    st.stop()


# ==================================================
# 4. SIDEBAR NAVIGATION
# ==================================================

with st.sidebar:

    st.subheader("Voice AI Agent")

    st.caption(
        "LIVE databases"
        if settings.mode == "live"
        else "DEMO · isolated local databases"
    )

    st.caption(
        "Gemini + LangChain"
        if settings.use_llm
        else "Deterministic demo extractor"
    )

    st.caption(
        "LangSmith enabled"
        if settings.tracing
        else "LangSmith disabled"
    )

    st.write("Schedule date:", store.date)

    page = st.radio(
        "Navigation",
        [
            "Dashboard",
            "Booking management", "Call simulator",
            "Technician schedule",
            "Knowledge base",
            "Human handoff",
            "Test cases",
            "Agent monitoring"
        ],
        label_visibility="collapsed"
    )

    if settings.mode == "demo":

        if st.button(
            "Reset demo data",
            width="stretch"
        ):

            store.close()

            logs.close()

            keys = [
                "services",
                "last_run",
                "test_results",
                "failure_message",
                "faq_result"
            ]

            for key in keys:

                st.session_state.pop(key, None)

            st.rerun()


# ==================================================
# 5. DISPLAY AGENT RESULTS
# ==================================================

def show_result(result):

    st.subheader("Agent response")

    # Display customer-agent conversation

    for message in result.get("transcript", []):

        role = (
            "assistant"
            if message["speaker"] == "agent"
            else "user"
        )

        with st.chat_message(role):

            st.write(message["text"])

    # Display execution metrics

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Status",
        result["status"]
    )

    col2.metric(
        "Human handoff",
        "Yes" if result["human_handoff"] else "No"
    )

    col3.metric(
        "Execution",
        f'{result["elapsed_ms"]} ms'
    )

    # Decision reason

    st.info(result["reason"])

    # Agent execution path

    st.write(
        "Agent path:",
        " → ".join(result["path"])
    )

    # Alternative appointments

    if result.get("alternatives"):

        st.write(
            "Available alternatives:",
            ", ".join(result["alternatives"])
        )

    # Waiting list allocation

    if result.get("waiting_assignment"):

        st.success(
            "Waiting list customer allocated"
        )

        st.json(
            result["waiting_assignment"]
        )

    # Structured JSON

    with st.expander("Structured JSON / decision"):

        st.json({

            key: value

            for key, value in result.items()

            if key not in (
                "transcript",
                "detail_text",
                "choice",
                "fail"
            )

        })

    # LangSmith or local run identification

    if settings.tracing:

        st.caption(
            "LangSmith run ID (verify in dashboard): "
            + result["run_id"]
        )

    else:

        st.caption(
            "Local run ID (not uploaded): "
            + result["run_id"]
        )


# ==================================================
# 6. DASHBOARD PAGE
# ==================================================

if page == "Dashboard":

    visits = store.visits()

    waiting_list = store.waiting()

    schedule = store.schedule()

    slots = store.slots()

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Repair visits",
        len(visits)
    )

    col2.metric(
        "Scheduled",
        len(schedule)
    )

    col3.metric(
        "Technicians",
        len({
            slot["technician_id"]
            for slot in slots
        })
    )

    col4.metric(
        "Waiting customers",
        sum(
            customer["status"] == "WAITING"
            for customer in waiting_list
        )
    )

    st.subheader("Tomorrow’s appointments")

    st.dataframe(
        visits,
        width="stretch",
        hide_index=True
    )

    st.subheader("Waiting list")

    st.dataframe(
        waiting_list,
        width="stretch",
        hide_index=True
    )


# ==================================================
# 7. CALL SIMULATOR PAGE
# ==================================================

elif page == "Booking management":
    from voice_ai.booking_ui import render_booking_page
    render_booking_page(store, graph, run, show_result)
elif page == "Call simulator":

    st.subheader("Customer call simulation")

    st.caption(
        "No real calls are placed. "
        "Use digits or bilingual text; optional follow-up "
        "details simulate customer speech."
    )

    visits = store.visits()

    labels = {

        visit["visit_id"]: (

            f'{visit["customer_id"]} · '
            f'{visit["name"]} · '
            f'{visit["appliance"]} · '
            f'{visit["status"]}'

        )

        for visit in visits

    }

    vid = st.selectbox(

        "Customer appointment",

        list(labels),

        format_func=lambda key: labels[key]

    )

    st.info(MENU)

    # Customer response form

    with st.form("call"):

        choice = st.text_input(

            "First reply (1, 2, 3, free text or blank for no answer)",

            value="1"

        )

        detail = st.text_area(

            "Follow-up customer reply",

            value=(
                "Problem: not spinning. "
                "Landmark: Apollo Pharmacy. "
                "Come at 9 AM."
            ),

            help=ASK

        )

        question = st.text_input(

            "Optional FAQ question",

            placeholder="What is the inspection charge?"

        )

        submitted = st.form_submit_button(

            "Run Voice AI agents",

            type="primary"

        )

    # Execute LangGraph agent workflow

    if submitted:

        # Remove any previous result

        st.session_state.pop("last_run", None)

        try:

            with st.spinner("Executing AI agents..."):

                st.session_state.last_run = run(

                    graph,

                    vid,

                    choice,

                    detail,

                    question

                )

        except Exception as e:

            # Detailed errors only during local development

            if settings.mode == "demo":

                st.error(
                    f"Agent execution failed: {str(e)}"
                )

                st.exception(e)

            else:

                st.error(
                    f"Agent execution failed: {type(e).__name__}"
                )

    # Display result

    if "last_run" in st.session_state:

        show_result(
            st.session_state.last_run
        )


# ==================================================
# 8. TECHNICIAN SCHEDULE PAGE
# ==================================================

elif page == "Technician schedule":

    st.subheader("Final confirmed schedule")

    st.caption(

        "Only confirmed, rescheduled and allocated waiting-list "
        "visits appear here. Pending visits keep their slots reserved."

    )

    st.dataframe(

        store.schedule(),

        width="stretch",

        hide_index=True

    )

    st.subheader("All slots (including reservations)")

    st.dataframe(

        store.slots(),

        width="stretch",

        hide_index=True

    )

    st.subheader("Call responses")

    st.dataframe(

        store.calls(),

        width="stretch",

        hide_index=True

    )


# ==================================================
# 9. RAG KNOWLEDGE BASE PAGE
# ==================================================

elif page == "Knowledge base":

    st.subheader("FAQ and price list")

    knowledge_data = [

        {

            "ID": entry["id"],

            "Question": entry["question"],

            "Answer": entry["answer"]

        }

        for entry in kb.entries

    ]

    st.dataframe(

        knowledge_data,

        width="stretch",

        hide_index=True

    )

    # RAG query form

    with st.form("rag"):

        query = st.text_input(

            "Ask a question",

            value="What is the inspection charge?"

        )

        submitted = st.form_submit_button(

            "Retrieve answer"

        )

    if submitted:

        try:

            with st.spinner("Searching knowledge base..."):

                st.session_state.faq_result = kb.ask(query)

        except Exception as e:

            if settings.mode == "demo":

                st.error(
                    f"RAG request failed: {str(e)}"
                )

                st.exception(e)

            else:

                st.error(
                    "RAG request failed: "
                    + type(e).__name__
                )

    if "faq_result" in st.session_state:

        result = st.session_state.faq_result

        if result["supported"]:

            st.success(result["answer"])

        else:

            st.warning(result["answer"])

        st.caption(

            f'Source: {result["source_id"] or "None — human review needed"}'

        )

    st.caption(

        "For a persisted human handoff, "
        "ask the question in the call simulator."

    )


# ==================================================
# 10. HUMAN HANDOFF PAGE
# ==================================================

elif page == "Human handoff":

    st.subheader("Human review queue")

    documents = logs.query(True)

    if not documents:

        st.info("No escalations yet.")

    for document in documents:

        with st.expander(

            f'{document["status"]} — {document["visit_id"]}'

        ):

            st.write(document["reason"])

            st.json(document)


# ==================================================
# 11. TEST CASES PAGE
# ==================================================

elif page == "Test cases":

    st.subheader("Eight mandatory test cases")

    st.caption(

        "Each test uses an isolated, fresh mock database. "
        "It never modifies shared live bookings. "
        "Run with deterministic input for reproducibility "
        "or select Gemini if configured."

    )

    chosen = st.selectbox(

        "Scenario",

        list(range(8)),

        format_func=lambda i: (
            f'{CASES[i][0]}. {CASES[i][1]}'
        )

    )

    actual_llm = st.checkbox(

        "Use configured Gemini model for test",

        disabled=not settings.use_llm

    )

    button1, button2 = st.columns(2)

    selected = []

    if button1.button(

        "Run selected test",

        type="primary"

    ):

        selected = [CASES[chosen]]

    if button2.button("Run all 8 tests"):

        selected = CASES

    # Execute test scenarios

    if selected:

        results = []

        with st.spinner(

            "Executing LangGraph workflows..."

        ):

            for case in selected:

                try:

                    result = execute_case(

                        case,

                        language if actual_llm else None

                    )

                    results.append(result)

                except Exception as e:

                    results.append({

                        "case": case[0],

                        "behaviour": case[1],

                        "expected": case[4],

                        "actual": type(e).__name__,

                        "passed": False

                    })

                    if settings.mode == "demo":

                        st.exception(e)

        st.session_state.test_results = results

    # Display test results

    results = st.session_state.get(

        "test_results",

        []

    )

    if results:

        passed = sum(

            result["passed"]

            for result in results

        )

        st.metric(

            "Passed",

            f"{passed}/{len(results)}"

        )

        summary = [

            {

                key: value

                for key, value in result.items()

                if key not in (

                    "result",

                    "evidence"

                )

            }

            for result in results

        ]

        st.dataframe(

            summary,

            width="stretch",

            hide_index=True

        )

        # Detailed results for each test

        for result in results:

            if "result" in result:

                test_status = (

                    "PASS"

                    if result["passed"]

                    else "FAIL"

                )

                with st.expander(

                    f'Case {result["case"]}: {test_status}'

                ):

                    show_result(result["result"])

                    st.json(result["evidence"])

        # Download test results

        st.download_button(

            "Download test results (JSON)",

            json.dumps(

                results,

                ensure_ascii=False,

                indent=2

            ),

            file_name="test_results.json",

            mime="application/json"

        )


# ==================================================
# 12. LANGSMITH AGENT MONITORING PAGE
# ==================================================

elif page == "Agent monitoring":

    st.subheader(

        "LangGraph and LangSmith monitoring"

    )

    st.write(

        "LangSmith tracing:",

        "Enabled"

        if settings.tracing

        else (

            "Disabled. Configure LANGSMITH_TRACING "
            "and LANGSMITH_API_KEY before recording traces."

        )

    )

    st.link_button(

        "Open LangSmith",

        "https://smith.langchain.com/"

    )

    st.caption(

        "Controlled failure is raised inside Decision Agent; "
        "a successful human handoff is not a failed execution."

    )

    # Generate failed trace

    if st.button("Generate controlled failed trace"):

        from voice_ai.scenarios import make_demo

        test_store, test_logs, test_graph = make_demo(language)

        try:

            run(

                test_graph,

                test_store.visit_id(1),

                "1",

                "Problem: not spinning. "
                "Landmark: Park. Come at 9 AM.",

                fail=True

            )

        except RuntimeError as e:

            st.session_state.failure_message = str(e)

        except Exception as e:

            st.session_state.failure_message = (

                f"Unexpected error: {type(e).__name__}"

            )

            if settings.mode == "demo":

                st.exception(e)

        finally:

            test_store.close()

            test_logs.close()

    if st.session_state.get("failure_message"):

        st.error(

            st.session_state.failure_message

        )

    # Conversation and decision logs

    documents = logs.query()

    st.subheader(

        "Saved conversation and decision documents"

    )

    if not documents:

        st.info("No conversation logs available.")

    for document in documents:

        with st.expander(

            f'{document["status"]} — {document["run_id"]}'

        ):

            st.json(document)