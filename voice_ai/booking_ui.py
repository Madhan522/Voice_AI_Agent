"""Streamlit booking UI. Reuses the existing LangGraph run and result renderer."""
import streamlit as st

from .booking import APPLIANCES, BookingError, available_slots, customers, reserve_slot


def _notice(kind, message):
    st.session_state["booking_notice"] = (kind, message)


def render_booking_page(store, graph, run, show_result):
    if st.session_state.get("booking_store_token") != id(store):
        for key in list(st.session_state):
            if key.startswith("booking_"):
                st.session_state.pop(key, None)
        st.session_state["booking_store_token"] = id(store)
    st.subheader("Booking management")
    st.caption("Mock customers · next-day technician availability · new booking IDs preserve cancellation history.")
    notice = st.session_state.pop("booking_notice", None)
    if notice:
        getattr(st, notice[0])(notice[1])

    new_tab, manage_tab = st.tabs(["Book or rebook", "Manage appointments"])

    with new_tab:
        all_customers = customers(store)
        if not all_customers:
            st.info("No mock customers found.")
        else:
            names = {
                row["customer_id"]: f'{row["customer_id"]} · {row["name"]}'
                for row in all_customers
            }
            customer_id = st.selectbox(
                "Customer", list(names), format_func=lambda cid: names[cid],
                key="booking_customer",
            )
            profile = next(row for row in all_customers if row["customer_id"] == customer_id)
            st.caption(f'Location: {profile["location"]}')
            appliance = st.selectbox("Appliance", APPLIANCES, key="booking_appliance")
            existing = [
                v for v in store.visits()
                if v["customer_id"] == customer_id and v["appliance"] == appliance
            ]
            if existing:
                with st.expander("Previous and current bookings"):
                    st.dataframe(
                        [{k: v.get(k) for k in ("visit_id", "appliance", "status", "start_time")}
                         for v in existing],
                        hide_index=True, width="stretch",
                    )

            slots = available_slots(store, appliance)
            st.subheader("Available technician slots")
            st.caption("Only compatible slots without an existing reservation are shown. Availability is checked again when you reserve.")
            st.metric("Free compatible slots", len(slots))
            if slots:
                st.dataframe(
                    [{"Technician": s["technician"], "Start": s["start_time"],
                      "End": s["end_time"]} for s in slots],
                    hide_index=True, width="stretch",
                )
            else:
                st.info("No compatible slots are currently free.")

            active = any(v["status"] != "CANCELLED" for v in existing)
            if profile["do_not_call"]:
                st.warning("This customer has opted out of calls. Contact support.")
            elif active:
                st.info("An active booking already exists for this appliance. Use Manage appointments instead.")
            elif slots:
                options = {s["slot_id"]: s for s in slots}
                with st.form("booking_reservation_form"):
                    slot_id = st.selectbox(
                        "Choose a slot", list(options),
                        format_func=lambda sid: (
                            f'{options[sid]["start_time"]}–{options[sid]["end_time"]}'
                            f' · {options[sid]["technician"]}'
                        ),
                        key="booking_new_slot",
                    )
                    problem = st.text_area(
                        "Appliance problem", max_chars=1000, key="booking_new_problem"
                    )
                    landmark = st.text_input(
                        "Address landmark", max_chars=300, key="booking_new_landmark"
                    )
                    submitted = st.form_submit_button("Reserve selected slot", type="primary")
                if submitted:
                    try:
                        result = reserve_slot(
                            store, customer_id, appliance, slot_id, problem, landmark
                        )
                    except BookingError as exc:
                        st.warning(str(exc))
                    except Exception as exc:
                        st.error(f"Reservation could not be completed ({type(exc).__name__}). Refresh current bookings before retrying.")
                    else:
                        st.session_state.pop("booking_last_result", None)
                        st.session_state["booking_focus"] = result["visit_id"]
                        _notice(
                            "success",
                            f'Booking reserved for {result["start_time"]} with {result["technician"]}. '
                            "Open Manage appointments to confirm it. The original cancelled visit remains unchanged.",
                        )
                        st.rerun()

    with manage_tab:
        st.subheader("Manage existing appointments")
        active_visits = [v for v in store.visits() if v["status"] != "CANCELLED"]
        if active_visits:
            labels = {
                v["visit_id"]: (
                    f'{v["customer_id"]} · {v["name"]} · {v["appliance"]}'
                    f' · {v["status"]} · {v["start_time"] or "No slot"}'
                    f' · {v["visit_id"]}'
                )
                for v in active_visits
            }
            focus = st.session_state.pop("booking_focus", None)
            if focus in labels:
                st.session_state["booking_manage_visit"] = focus
            if st.session_state.get("booking_manage_visit") not in labels:
                st.session_state.pop("booking_manage_visit", None)
            vid = st.selectbox(
                "Active appointment", list(labels), format_func=lambda x: labels[x],
                key="booking_manage_visit",
            )
            visit = store.visit(vid)
            a, b, c = st.columns(3)
            a.metric("Status", visit["status"])
            b.metric("Reserved time", visit["start_time"] or "None")
            c.metric("Technician ID", visit["technician_id"] or "None")

            if visit["do_not_call"]:
                st.warning("This customer has opted out of calls. The outbound-call simulator cannot change this visit; contact support.")
            else:
                if visit["slot_id"] and visit["status"] not in (
                    "CONFIRMED", "RESCHEDULED", "WAITLIST_SCHEDULED"
                ):
                    with st.form(f"booking_confirm_{vid}"):
                        problem = st.text_area(
                            "Appliance problem", value=visit.get("problem") or "",
                            max_chars=1000,
                        )
                        landmark = st.text_input(
                            "Address landmark", value=visit.get("landmark") or "",
                            max_chars=300,
                        )
                        st.caption(f'Confirmation uses the reserved time: {visit["start_time"]}.')
                        confirm = st.form_submit_button("Confirm appointment", type="primary")
                    if confirm:
                        if not problem.strip() or not landmark.strip():
                            st.warning("Enter the problem and landmark before confirming.")
                        else:
                            try:
                                result = run(
                                    graph, vid, "1",
                                    f"Problem: {problem.strip()}. Landmark: {landmark.strip()}. "
                                    f'Come at {visit["start_time"]}.',
                                )
                            except Exception as exc:
                                st.session_state.pop("booking_last_result", None)
                                _notice("error", f"Agent execution failed ({type(exc).__name__}). Check the current appointment and LangSmith before retrying.")
                            else:
                                st.session_state["booking_last_result"] = result
                                _notice("success" if result["status"] == "CONFIRMED" else "warning",
                                        f'Agent result: {result["status"]}')
                            st.rerun()

                st.markdown("**Cancel appointment**")
                st.caption("This releases the reservation and automatically offers it to the highest-priority compatible waiting customer. Otherwise the slot becomes available for a new booking.")
                consent = st.checkbox(
                    "I want to cancel this selected appointment.",
                    key=f"booking_cancel_consent_{vid}",
                )
                if st.button(
                    "Cancel selected appointment",
                    disabled=not consent,
                    key=f"booking_cancel_{vid}",
                ):
                    try:
                        result = run(graph, vid, "2")
                    except Exception as exc:
                        st.session_state.pop("booking_last_result", None)
                        _notice("error", f"Cancellation execution failed ({type(exc).__name__}). Inspect the current booking before retrying.")
                    else:
                        st.session_state["booking_last_result"] = result
                        _notice("success" if result["status"] == "CANCELLED" else "warning",
                                f'Agent result: {result["status"]}')
                    st.rerun()
                st.caption("To change an active visit to a different time, use option 3 in Call simulator.")
        else:
            st.info("No active appointments. Use Book or rebook to make a new one.")

        result = st.session_state.get("booking_last_result")
        if result:
            st.caption(f'Last action for visit: {result["visit_id"]}')
            show_result(result)
