"""Session-owned parking world and its entry/exit transitions."""

from datetime import datetime

from parking_agent import DEFAULT_WEIGHTS, rank_slots


class ParkingEnvironment:
    def __init__(self):
        self.slots = []
        self.queue = []
        self.history = []
        self.decision = None
        self.latest = None
        self.serial = 0
        for index, zone in enumerate("ABCD"):
            for number, kind in enumerate(("Car", "Bike", "Car", "EV", "Bike"), 1):
                self.slots.append(dict(id=f"{zone}{number:02}", zone=zone, type=kind,
                                       distance=10 + 18 * index + 2 * number,
                                       rate=24 - 5 * index + number, vehicle=None))
        for kind in ("Car", "Bike", "EV", "Car", "Bike", "Car"):
            self.enter(kind)

    def record(self, event, vehicle, kind, slot=None):
        self.history.append(dict(step=len(self.history) + 1,
                                 timestamp=datetime.now().astimezone().isoformat(timespec="seconds"), event=event,
                                 vehicle=vehicle, type=kind, slot=slot or "—"))

    def consider(self, vehicle, kind, weights):
        rows = rank_slots(self.slots, kind, weights)
        self.decision = dict(vehicle=vehicle, kind=kind, weights=tuple(weights), rows=rows)
        if not rows:
            return False
        self.latest = rows[0]["slot"]
        slot = next(s for s in self.slots if s["id"] == self.latest)
        slot["vehicle"] = vehicle
        self.record("Allocated", vehicle, kind, self.latest)
        return True

    def enter(self, kind, weights=DEFAULT_WEIGHTS):
        vehicle = f"{kind.upper()}-{self.serial + 1:03}"
        if not self.consider(vehicle, kind, weights):
            self.queue.append((vehicle, kind))
            self.record("Queued", vehicle, kind)
        self.serial += 1
        return vehicle

    def exit(self, slot_id, weights=DEFAULT_WEIGHTS):
        slot = next((s for s in self.slots if s["id"] == slot_id), None)
        if not slot or slot["vehicle"] is None:
            raise ValueError("Select an occupied slot.")
        # Validate preferences before changing state if a queued decision is due.
        waiting = next((item for item in self.queue if item[1] == slot["type"]), None)
        if waiting:
            rank_slots(self.slots, waiting[1], weights)
        self.record("Exited", slot["vehicle"], slot["type"], slot_id)
        slot["vehicle"] = None
        if self.latest == slot_id:
            self.latest = None
        # Only this bay became free. Serve the oldest compatible waiting vehicle.
        if waiting:
            self.consider(*waiting, weights)
            self.queue.remove(waiting)
