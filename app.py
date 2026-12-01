from base64 import b64encode
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from parking_agent import DEFAULT_WEIGHTS, TYPES
from parking_environment import ParkingEnvironment


CAR = """<svg viewBox="0 0 48 24" aria-hidden="true"><rect x="3" y="3" width="42" height="18" rx="7" fill="currentColor"/>
<path d="m13 5 3 3v8l-3 3h-2l1-7-1-7zm18 0h3l2 7-2 7h-3l2-7z" fill="#172430"/>
<path d="M42 7v3m0 4v3" stroke="#fff3bf" stroke-width="2"/></svg>"""
BIKE = """<svg viewBox="0 0 48 24" aria-hidden="true"><g stroke="currentColor" fill="none" stroke-width="3">
<circle cx="11" cy="16" r="6"/><circle cx="36" cy="16" r="6"/><path d="m11 16 9-10 5 10H11m14 0 7-11 4 11M16 5h7m6-3h4"/></g></svg>"""


def vehicle_image(svg):
    svg = svg.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ').replace("currentColor", "#e5effa")
    data = b64encode(svg.encode()).decode()
    return f'<img alt="" width="36" height="18" src="data:image/svg+xml;base64,{data}">'


def parking_map(env):
    parts = ['<div class="lot" role="group" aria-label="Campus parking map">']
    images = {"Bike": vehicle_image(BIKE), "Car": vehicle_image(CAR)}
    for zone in "ABCD":
        if zone == "C":
            parts.append('<div class="lane"><b>Entrance　→</b><i></i>→</div>')
        parts.append(f'<div class="bay-row"><b class="zone">{zone}</b>')
        for slot in (s for s in env.slots if s["zone"] == zone):
            state = "latest" if slot["id"] == env.latest else "busy" if slot["vehicle"] else "free"
            icon = images["Bike" if slot["type"] == "Bike" else "Car"]
            symbol = {"EV": "ϟ", "Bike": "◇", "Car": "P"}[slot["type"]]
            detail = (f"{slot['id']} · {slot['type']} · {slot['vehicle'] or 'Available'} · "
                      f"{slot['distance']} m · ₹{slot['rate']}/hour")
            parts.append(f'<div class="bay {state}" tabindex="0" aria-label="{detail}">'
                         f'<span>{slot["id"]}</span><div class="glyph">{icon if slot["vehicle"] else symbol}</div>'
                         f'<small>{slot["type"]}</small><span class="tip">{detail}</span></div>')
        parts.append('</div>')
    parts.append('</div>')
    return "".join(parts)


st.set_page_config(page_title="SmartPark AI", page_icon="🅿️", layout="wide")
st.html(Path(__file__).with_name("dashboard.css"))
if "world" not in st.session_state:
    st.session_state.world = ParkingEnvironment()
env = st.session_state.world

with st.sidebar:
    st.subheader("Simulation controls")
    st.caption("Utility preferences")
    labels = ("Distance", "Cost", "Congestion")
    for label, default in zip(labels, DEFAULT_WEIGHTS):
        st.session_state.setdefault(label, default)
    weights = tuple(st.slider(label, 0, 100, key=label) for label in labels)
    if sum(weights):
        st.caption("Effective shares · " + " / ".join(f"{w/sum(weights):.0%}" for w in weights))
    else:
        st.warning("Raise a preference to enable vehicle actions.")
    st.divider()
    kind = st.selectbox("Arriving vehicle", TYPES, key="arriving")
    if st.button("Simulate entry", type="primary", disabled=not sum(weights)):
        env.enter(kind, weights)
    occupied = {s["id"]: s["vehicle"] for s in env.slots if s["vehicle"]}
    leaving = st.selectbox("Departing vehicle", list(occupied),
                           format_func=lambda key: f"{key} · {occupied[key]}", key="departing")
    if st.button("Simulate exit", disabled=not occupied or not sum(weights)):
        env.exit(leaving, weights)
        st.rerun()
    st.divider()
    def reset():
        st.session_state.world = ParkingEnvironment()
        st.session_state.arriving = TYPES[0]
        st.session_state.departing = next(s["id"] for s in st.session_state.world.slots if s["vehicle"])
        for label, default in zip(labels, DEFAULT_WEIGHTS):
            st.session_state[label] = default

    st.button("Reset simulation", on_click=reset)

city = b64encode(Path(__file__).with_name("campus.svg").read_bytes()).decode()
st.html(f'<header class="mast"><div><h1>SmartPark AI</h1>'
        f'<p>Intelligent Parking Allocation Agent</p></div>'
        f'<img alt="" src="data:image/svg+xml;base64,{city}"></header>')
used = sum(s["vehicle"] is not None for s in env.slots)
for column, label, value in zip(st.columns(4), ("Total slots", "Available", "Occupied", "Waiting"),
                                (len(env.slots), len(env.slots)-used, used, len(env.queue))):
    column.metric(label, value)

left, right = st.columns([1.6, 1])
with left:
    st.subheader("Parking map")
    st.html('<div class="legend"><b style="color:#26835e">●</b> Available　'
            '<b style="color:#b25150">●</b> Occupied　<b style="color:#366fbb">●</b> Latest allocation</div>'
            + parking_map(env))
with right:
    decision = env.decision
    rows = decision["rows"]
    st.subheader("AI decision")
    with st.container(border=True, key="decision_card"):
        st.caption(f"Last evaluation · {decision['vehicle']}")
        if rows:
            best = rows[0]
            st.html(f'<div class="result"><strong>{best["slot"]}</strong><span>Utility {best["utility"]:.3f}</span></div>')
            st.write(f"Of {len(rows)} free {decision['kind']} bays, {best['slot']} earned the "
                     f"highest utility ({best['utility']:.3f}). It is {best['metres']} m away, "
                     f"costs ₹{best['rate']}/hour and its zone was {best['congestion']:.0%} free.")
            terms = [f"{w/sum(decision['weights']):.2f} × {best[k]:.3f}" for w, k in
                     zip(decision["weights"], ("distance", "cost", "congestion"))]
            for label, key, weight in zip(labels, ("distance", "cost", "congestion"), decision["weights"]):
                contribution = best[key] * weight / sum(decision["weights"])
                st.html(f'<div class="part"><span>{label}</span><i><b style="width:{100*contribution:.2f}%"></b></i>'
                        f'<strong>{contribution:.3f}</strong></div>')
            st.caption("Weighted contributions · distance + cost + congestion")
            st.caption(" + ".join(terms) + f" ≈ {best['utility']:.3f}")
        else:
            st.subheader("Vehicle queued")
            st.write(f"All {decision['kind']} bays were occupied. The vehicle will be reconsidered when one opens.")

scores, activity, charts = st.tabs(["Candidate scores", "Queue & history", "Zone occupancy"])
with scores:
    st.caption("Available compatible bays at decision time. Higher scores are better. Equal utilities use slot ID order.")
    if rows:
        frame = pd.DataFrame(rows)
        frame.columns = ["Slot", "Distance (m)", "₹/hour", "Distance score", "Cost score", "Congestion score", "Utility"]
        frame.insert(0, "Rank", range(1, len(frame) + 1))
        st.dataframe(frame.round(3),
                     hide_index=True, use_container_width=True)
    else:
        st.info("No compatible candidates in the last evaluation.")
with activity:
    st.subheader("Waiting queue")
    if env.queue:
        st.dataframe(pd.DataFrame(env.queue, columns=["Vehicle", "Type"]), hide_index=True)
    else:
        st.caption("No vehicles waiting.")
    st.subheader("Allocation history")
    st.dataframe(pd.DataFrame(reversed(env.history)), hide_index=True, use_container_width=True)
with charts:
    counts = pd.DataFrame(env.slots).groupby("zone")["vehicle"].agg(["count", "size"])
    fig = go.Figure()
    for label, data, color in [("Occupied", counts["count"], "#aa3946"),
                               ("Available", counts["size"] - counts["count"], "#19764f")]:
        fig.add_bar(name=label, x=counts.index, y=data, marker_color=color)
    fig.update_layout(barmode="stack", xaxis_title="Zone", yaxis_title="Parking slots",
                      height=330, yaxis_dtick=1, margin=dict(t=20, b=30))
    st.plotly_chart(fig, use_container_width=True)


