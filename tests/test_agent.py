import unittest

from parking_agent import rank_slots
from parking_environment import ParkingEnvironment


class AgentTests(unittest.TestCase):
    def setUp(self):
        self.env = ParkingEnvironment()

    def test_sample_world(self):
        self.assertEqual(len({s["id"] for s in self.env.slots}), 20)
        self.assertEqual(sum(bool(s["vehicle"]) for s in self.env.slots), 6)
        self.assertEqual(self.env.latest, self.env.decision["rows"][0]["slot"])

    def test_preferences_and_constraints(self):
        slots = self.env.slots
        by_distance = rank_slots(slots, "EV", (1, 0, 0))
        by_cost = rank_slots(slots, "EV", (0, 1, 0))
        candidates = [s for s in slots if s["type"] == "EV" and not s["vehicle"]]
        self.assertEqual({r["slot"] for r in by_cost}, {s["id"] for s in candidates})
        self.assertEqual(by_distance[0]["metres"], min(s["distance"] for s in candidates))
        self.assertEqual(by_cost[0]["rate"], min(s["rate"] for s in candidates))
        self.assertNotEqual(by_cost[0]["slot"], by_distance[0]["slot"])

    def test_weighted_score_and_tie(self):
        slots = [dict(id=key, type="Car", distance=15, rate=20, zone="A", vehicle=None)
                 for key in ("A02", "A01", "A03")]
        slots[-1]["vehicle"] = "CAR-001"
        rows = rank_slots(slots, "Car")
        self.assertEqual(rows[0]["slot"], "A01")
        self.assertAlmostEqual(rows[0]["utility"], .5 + .3 + .2 * 2/3)

    def test_invalid_preferences(self):
        for weights in ((0, 0, 0), (-1, 100, 1)):
            with self.assertRaises(ValueError):
                self.env.enter("Car", weights)
        self.assertEqual(self.env.serial, 6)

    def test_every_arrival_preserves_existing_assignments(self):
        for kind in ("Car", "Bike", "EV"):
            for _ in range(9):
                before = {s["id"]: s["vehicle"] for s in self.env.slots}
                free = {s["id"] for s in self.env.slots if s["type"] == kind and not s["vehicle"]}
                vehicle = self.env.enter(kind)
                changed = [s for s in self.env.slots if s["vehicle"] != before[s["id"]]]
                if free:
                    self.assertEqual(len(changed), 1)
                    self.assertIn(changed[0]["id"], free)
                    self.assertEqual(changed[0]["vehicle"], vehicle)
                else:
                    self.assertEqual(changed, [])
                    self.assertIn((vehicle, kind), self.env.queue)
        parked = [s["vehicle"] for s in self.env.slots]
        self.assertEqual(len(set(parked)), 20)
        self.assertNotIn(None, parked)

    def test_allocation_uses_normalized_weighted_maximum(self):
        # First bay is nearest, last is cheapest, middle offers a compromise.
        slots = [dict(id=key, type="Car", zone="A", vehicle=None, distance=d, rate=r)
                 for key, d, r in (("A01", 10, 20), ("A02", 12, 12), ("A03", 20, 10))]
        for weights, winner in [((5, 3, 2), "A02"), ((1, 0, 0), "A01"), ((0, 1, 0), "A03")]:
            self.env.slots = [s.copy() for s in slots]
            self.env.enter("Car", weights)
            self.assertEqual(self.env.latest, winner)
            if weights == (5, 3, 2):
                for row, expected in zip(self.env.decision["rows"], (.84, .70, .50)):
                    self.assertAlmostEqual(row["utility"], expected)

    def test_exit_releases_only_selected_bay(self):
        before = {s["id"]: s["vehicle"] for s in self.env.slots}
        self.env.exit(self.env.latest)
        slot_id = self.env.history[-1]["slot"]
        self.assertEqual(self.env.history[-1]["vehicle"], before[slot_id])
        before[slot_id] = None
        self.assertEqual({s["id"]: s["vehicle"] for s in self.env.slots}, before)
        with self.assertRaises(ValueError):
            self.env.exit(slot_id)

    def test_queue_skips_incompatible_and_keeps_order(self):
        env = self.env
        for kind in ("Bike", "EV"):
            while rank_slots(env.slots, kind):
                env.enter(kind)
        first = env.enter("Bike")
        second = env.enter("EV")
        third = env.enter("EV")
        bay = next(s for s in env.slots if s["type"] == "EV")
        env.exit(bay["id"])
        self.assertEqual(bay["vehicle"], second)
        self.assertEqual(env.queue, [(first, "Bike"), (third, "EV")])
        self.assertEqual([e["event"] for e in env.history[-2:]], ["Exited", "Allocated"])


if __name__ == "__main__":
    unittest.main()
