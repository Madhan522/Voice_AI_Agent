"""Isolated SQLite tests: no live credentials, API requests or database writes."""
import unittest

from voice_ai.booking import BookingError, available_slots, reserve_slot
from voice_ai.store import Store


class TestBookingManagement(unittest.TestCase):
    def setUp(self):
        self.store = Store(date="2026-12-28")
        self.date = self.store.date

    def tearDown(self):
        self.store.close()

    def reserve(self, cid, slot, appliance="Washing Machine"):
        return reserve_slot(self.store, cid, appliance, slot, "Not working", "Main road")

    def test_only_compatible_free_slots(self):
        slots = available_slots(self.store, "Washing Machine")
        self.assertEqual({s["technician_id"] for s in slots}, {"T001", "T003"})
        self.assertTrue(slots)
        occupied = {v["slot_id"] for v in self.store.slots() if v["visit_id"]}
        self.assertTrue(all(s["slot_id"] not in occupied for s in slots))

    def test_confirm_cancel_auto_allocate_then_rebook(self):
        old = self.store.visit_id(1)
        confirmed = self.store.decide(
            old, "confirm",
            {"problem": "Not spinning", "landmark": "Park", "preferred_time": "09:00"},
        )
        self.assertEqual(confirmed["status"], "CONFIRMED")
        cancelled = self.store.decide(old, "cancel", {})
        self.assertEqual(cancelled["status"], "CANCELLED")
        self.assertEqual(cancelled["waiting_assignment"]["customer_id"], "C011")
        waiting_visit = cancelled["waiting_assignment"]["visit_id"]
        self.assertEqual(self.store.visit(waiting_visit)["slot_id"], self.store.slot_id("T001", "09:00"))

        slot = available_slots(self.store, "Washing Machine")[0]
        new = self.reserve("C001", slot["slot_id"])
        self.assertNotEqual(new["visit_id"], old)
        self.assertEqual(self.store.visit(old)["status"], "CANCELLED")
        self.assertEqual(self.store.visit(new["visit_id"])["status"], "BOOKED")
        self.assertEqual(self.store.visit(waiting_visit)["status"], "WAITLIST_SCHEDULED")
        self.assertEqual(self.store.visit(waiting_visit)["slot_id"], self.store.slot_id("T001", "09:00"))

        confirmed_again = self.store.decide(
            new["visit_id"], "confirm",
            {"problem": "Not spinning", "landmark": "Park", "preferred_time": slot["start_time"]},
        )
        self.assertEqual(confirmed_again["status"], "CONFIRMED")
        records = [s["slot_id"] for s in self.store.slots() if s["visit_id"]]
        self.assertEqual(len(records), len(set(records)))
        self.assertEqual(self.store.visit(old)["status"], "CANCELLED")

    def test_existing_active_duplicate_is_rejected(self):
        slot = available_slots(self.store, "Washing Machine")[0]
        with self.assertRaisesRegex(BookingError, "already has an active"):
            self.reserve("C001", slot["slot_id"])

    def test_occupied_slot_is_rejected_even_with_stale_ui(self):
        slot = available_slots(self.store, "Washing Machine")[0]
        self.reserve("C013", slot["slot_id"])
        with self.assertRaisesRegex(BookingError, "no longer available"):
            self.reserve("C014", slot["slot_id"])

    def test_incompatible_technician_is_rejected(self):
        with self.assertRaisesRegex(BookingError, "no longer available or compatible"):
            self.reserve("C013", self.store.slot_id("T002", "14:00"))

    def test_reservation_updates_waiting_list_and_audit_event(self):
        slot = available_slots(self.store, "Washing Machine")[0]
        new = self.reserve("C013", slot["slot_id"])
        self.assertEqual(new["status"], "BOOKED")
        waiting = next(w for w in self.store.waiting() if w["customer_id"] == "C013")
        self.assertEqual(waiting["status"], "SCHEDULED")
        self.assertTrue(any(
            row["visit_id"] == new["visit_id"] and row["stage"] == "booking"
            for row in self.store.calls()
        ))
        self.assertFalse(any(v for v in self.store.schedule() if v["status"] == "BOOKED"))

    def test_cancellation_without_waiting_match_frees_slot(self):
        slot = available_slots(self.store, "Microwave")[0]
        new = self.reserve("C014", slot["slot_id"], "Microwave")
        confirmed = self.store.decide(
            new["visit_id"], "confirm",
            {"problem": "Not heating", "landmark": "Park", "preferred_time": slot["start_time"]},
        )
        self.assertEqual(confirmed["status"], "CONFIRMED")
        # No other waiting customer is eligible in this isolated scenario.
        with self.store.tx() as c:
            self.store.q(c, "UPDATE waiting_list SET status='SCHEDULED'")
        result = self.store.decide(new["visit_id"], "cancel", {})
        self.assertIsNone(result["waiting_assignment"])
        self.assertTrue(any(s["slot_id"] == slot["slot_id"]
                            for s in available_slots(self.store, "Microwave")))

    def test_customer_overlapping_visit_rejected(self):
        # C001 has a 09:00 washer appointment; attempt a different appliance
        # with a free compatible slot at an overlapping time when possible.
        # Cancel another visit after marking all waitlist rows scheduled.
        with self.store.tx() as c:
            self.store.q(c, "UPDATE waiting_list SET status='SCHEDULED'")
        self.store.decide(self.store.visit_id(5), "cancel", {})
        with self.assertRaisesRegex(BookingError, "another visit at this time"):
            self.reserve("C001", self.store.slot_id("T002", "09:00"), "Air Conditioner")

    def test_optout_cannot_start_outbound_booking(self):
        self.store.decide(self.store.visit_id(1), "opt_out", {})
        slot = available_slots(self.store, "Microwave")[0]
        with self.assertRaisesRegex(BookingError, "opted out"):
            self.reserve("C001", slot["slot_id"], "Microwave")


if __name__ == "__main__":
    unittest.main()
