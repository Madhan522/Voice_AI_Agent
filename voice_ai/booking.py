"""Transactional booking/rebooking for the existing Voice AI Agent store.

The original scheduling schema and Store.tx() lock are reused. No database
reset or migration is required.
"""
from datetime import datetime, timezone
from uuid import uuid4

APPLIANCES = ("Washing Machine", "Refrigerator", "Air Conditioner", "Microwave")


class BookingError(ValueError):
    """A user-correctable booking conflict or validation error."""


def customers(store):
    with store.tx() as c:
        return store.rows(
            c, "SELECT customer_id,name,location,do_not_call FROM customers ORDER BY customer_id"
        )


def _free_slots(store, c, appliance):
    rows = store.rows(
        c,
        """SELECT s.slot_id,s.technician_id,s.start_time,s.end_time,
                  t.name AS technician,t.specialization
           FROM technician_slots s
           JOIN technicians t ON t.technician_id=s.technician_id
           WHERE s.visit_date=?
             AND NOT EXISTS (SELECT 1 FROM visits v WHERE v.slot_id=s.slot_id)
             AND NOT EXISTS (SELECT 1 FROM final_schedule f WHERE f.slot_id=s.slot_id)
           ORDER BY s.start_time,s.technician_id""",
        (store.date,),
    )
    return [
        row for row in rows
        if appliance in [item.strip() for item in row["specialization"].split(",")]
    ]


def available_slots(store, appliance):
    """Return only currently unreserved, compatible slots (next-day snapshot)."""
    if appliance not in APPLIANCES:
        raise BookingError("Select a supported appliance.")
    with store.tx() as c:
        return _free_slots(store, c, appliance)


def reserve_slot(store, customer_id, appliance, slot_id, problem, landmark):
    """Create a fresh BOOKED visit; never reactivate or delete a cancelled visit.

    Availability is checked again under Store.tx(), which also serializes the
    original cancellation/rescheduling logic in PostgreSQL. The UNIQUE
    constraint on visits.slot_id protects against double booking.
    """
    problem = (problem or "").strip()
    landmark = (landmark or "").strip()
    if appliance not in APPLIANCES:
        raise BookingError("Select a supported appliance.")
    if not problem or not landmark:
        raise BookingError("Enter the appliance problem and address landmark.")
    if len(problem) > 1000 or len(landmark) > 300:
        raise BookingError("Please shorten the problem or landmark.")

    with store.tx() as c:
        customer = store.rows(
            c, "SELECT customer_id,do_not_call FROM customers WHERE customer_id=?",
            (customer_id,),
        )
        if not customer:
            raise BookingError("Unknown customer.")
        if customer[0]["do_not_call"]:
            raise BookingError(
                "This customer has opted out of calls. Contact support for an authorized booking."
            )

        active = store.rows(
            c,
            """SELECT visit_id FROM visits
               WHERE customer_id=? AND appliance=? AND visit_date=?
                 AND status<>'CANCELLED'""",
            (customer_id, appliance, store.date),
        )
        if active:
            raise BookingError(
                "This customer already has an active visit for that appliance. "
                "Use Manage appointments or the Call simulator."
            )

        chosen = next(
            (slot for slot in _free_slots(store, c, appliance) if slot["slot_id"] == slot_id),
            None,
        )
        if not chosen:
            raise BookingError("This slot is no longer available or compatible. Select another.")

        overlapping = store.rows(
            c,
            """SELECT v.visit_id FROM visits v
               JOIN technician_slots s ON s.slot_id=v.slot_id
               WHERE v.customer_id=? AND v.visit_date=?
                 AND v.status<>'CANCELLED'
                 AND s.start_time<? AND s.end_time>?""",
            (customer_id, store.date, chosen["end_time"], chosen["start_time"]),
        )
        if overlapping:
            raise BookingError("The customer has another visit at this time. Choose another slot.")

        vid = f"{store.date}-B-{uuid4().hex}"
        reason = "Customer selected an available compatible slot; awaiting confirmation."
        store.q(
            c,
            """INSERT INTO visits(visit_id,customer_id,appliance,visit_date,
                                  slot_id,status,problem,landmark,reason)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (vid, customer_id, appliance, store.date, slot_id, "BOOKED",
             problem, landmark, reason),
        )
        # A waiting customer who explicitly books a slot must not be allocated
        # a second visit by the automatic cancellation reassignment process.
        store.q(
            c,
            """UPDATE waiting_list SET status='SCHEDULED'
               WHERE customer_id=? AND appliance=? AND visit_date=? AND status='WAITING'""",
            (customer_id, appliance, store.date),
        )
        # Add a SQL audit event atomically with the reservation. This is a UI
        # reservation, not a simulated call or LangSmith execution.
        store.q(
            c,
            """INSERT INTO call_responses
               (response_id,run_id,visit_id,stage,response,status,created_at)
               VALUES (?,?,?,?,?,?,?)""",
            (str(uuid4()), str(uuid4()), vid, "booking",
             f"Reserved {slot_id} through booking management", "BOOKED",
             datetime.now(timezone.utc).isoformat()),
        )
        return {
            "visit_id": vid,
            "customer_id": customer_id,
            "appliance": appliance,
            "status": "BOOKED",
            "slot_id": slot_id,
            "technician": chosen["technician"],
            "start_time": chosen["start_time"],
            "end_time": chosen["end_time"],
        }
