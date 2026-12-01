"""Pure decision logic. Evaluating a vehicle never changes the environment."""

from math import isfinite

DEFAULT_WEIGHTS = (50, 30, 20)
TYPES = ("Car", "Bike", "EV")


def rank_slots(slots, vehicle, weights=DEFAULT_WEIGHTS):
    if vehicle not in TYPES:
        raise ValueError("Unknown vehicle type")
    if len(weights) != 3 or any(not isfinite(w) or w < 0 for w in weights) or not sum(weights):
        raise ValueError("Choose at least one positive preference and no negative weights.")
    # The goal is to park legally. Occupancy and bay type are hard constraints.
    candidates = [s for s in slots if s["vehicle"] is None and s["type"] == vehicle]
    if not candidates:
        return []

    def suitability(value, values):
        low, high = min(values), max(values)
        return 1.0 if high == low else (high - value) / (high - low)

    distances = [s["distance"] for s in candidates]
    rates = [s["rate"] for s in candidates]
    rows = []
    for slot in candidates:
        zone = [s for s in slots if s["zone"] == slot["zone"]]
        # A less occupied zone offers a less congested approach.
        ease = sum(s["vehicle"] is None for s in zone) / len(zone)
        scores = (suitability(slot["distance"], distances), suitability(slot["rate"], rates), ease)
        utility = sum(w * score for w, score in zip(weights, scores)) / sum(weights)
        rows.append(dict(slot=slot["id"], metres=slot["distance"], rate=slot["rate"],
                         distance=scores[0], cost=scores[1], congestion=ease, utility=utility))
    return sorted(rows, key=lambda r: (-r["utility"], r["slot"]))
