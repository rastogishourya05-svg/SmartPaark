import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest


class DashboardTests(unittest.TestCase):
    def test_statistics_and_reset(self):
        app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"),
                                default_timeout=60).run()

        def check_totals():
            self.assertFalse(app.exception)
            world = app.session_state["world"]
            used = sum(s["vehicle"] is not None for s in world.slots)
            self.assertEqual([int(m.value) for m in app.metric],
                             [len(world.slots), len(world.slots) - used, used, len(world.queue)])

        check_totals()
        initial = app.session_state["world"]
        original_slots = [s.copy() for s in initial.slots]
        original_decision = initial.decision
        app.slider[0].set_value(99)
        app.selectbox[0].select("EV")
        for _ in range(4):
            app.button[0].click().run()
            check_totals()
        self.assertEqual(int(app.metric[3].value), 1)
        bay = next(s["id"] for s in initial.slots if s["type"] == "EV")
        app.selectbox[1].select(bay)
        app.button[1].click().run()
        check_totals()
        self.assertEqual(int(app.metric[3].value), 0)
        app.button[2].click().run()
        check_totals()
        reset = app.session_state["world"]
        self.assertEqual(reset.slots, original_slots)
        self.assertEqual(reset.decision, original_decision)
        self.assertEqual((reset.serial, len(reset.history), reset.queue), (6, 6, []))
        self.assertEqual([s.value for s in app.slider], [50, 30, 20])
        self.assertEqual(app.selectbox[0].value, "Car")
