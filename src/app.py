# src/app.py
"""
CauldronWatch — Operations Dashboard
Comments written in developer voice: checking, initialize, write.
"""

from pathlib import Path
import sys
import warnings

# checking project root on sys.path so local imports resolve
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# silence non-actionable warnings during demos
warnings.filterwarnings("ignore", category=FutureWarning)
warnings.filterwarnings("ignore", category=UserWarning)

import streamlit as st
import pandas as pd
import datetime
import random
import time
import plotly.express as px
import pydeck as pdk

# domain modules
from src.anomaly import detect, resolve_data_path, get_project_root
from src.routing import suggest_reassign
from src.matching import match_once, build_travel_matrix

# app config
st.set_page_config(page_title="CauldronWatch — Operations", layout="wide")
DATA_PATH = resolve_data_path()
DATA_DIR = DATA_PATH.parent

# ensure session state keys exist for UI feedback
if "_last_action" not in st.session_state:
    st.session_state["_last_action"] = None
    st.session_state["_last_msg"] = ""

# ---------- Helper callbacks (define before UI so buttons can reference them) ----------
def _insert_test_alert():
    # creating a synthetic alert row and appending to CSV
    row = {
        "timestamp": datetime.datetime.now().isoformat(),
        "cauldron_id": f"C{random.randint(1,10)}",
        "volume": random.randint(8, 60),
        "temp": random.randint(10, 25),
        "ticket_id": None,
        "courier": random.choice(["Witch A","Witch B","Witch C","Wizard D"]),
        "location_lat": 32.778 + random.uniform(-0.01, 0.01),
        "location_lon": -96.798 + random.uniform(-0.01, 0.01)
    }
    try:
        pd.DataFrame([row]).to_csv(DATA_PATH, mode="a", header=not DATA_PATH.exists(), index=False)
        st.session_state["_last_action"] = "inserted_alert"
        st.session_state["_last_msg"] = "Inserted test alert"
    except Exception as e:
        st.session_state["_last_action"] = "error"
        st.session_state["_last_msg"] = f"Write error: {e}"

def _clear_telemetry():
    # truncating the live CSV to header-only
    try:
        EXPECTED_COLS = ["timestamp","cauldron_id","volume","temp","ticket_id","courier","location_lat","location_lon"]
        pd.DataFrame(columns=EXPECTED_COLS).to_csv(DATA_PATH, index=False)
        st.session_state["_last_action"] = "cleared"
        st.session_state["_last_msg"] = "Telemetry cleared"
    except Exception as e:
        st.session_state["_last_action"] = "error"
        st.session_state["_last_msg"] = f"Clear error: {e}"

def _run_matching_once():
    # single-cycle matcher; non-blocking for small datasets
    try:
        EXPECTED_COLS = ["timestamp","cauldron_id","volume","temp","ticket_id","courier","location_lat","location_lon"]
        caul = pd.read_csv(DATA_PATH) if DATA_PATH.exists() else pd.DataFrame(columns=EXPECTED_COLS)
        couriers_path = DATA_DIR / "couriers.csv"
        if couriers_path.exists():
            cour = pd.read_csv(couriers_path)
        else:
            uniq = sorted(caul["courier"].dropna().unique().tolist()) if not caul.empty else ["Witch A","Witch B"]
            cour = pd.DataFrame([{"id":u,"capacity":10,"available":True,"location_lat":None,"location_lon":None} for u in uniq])
        travel = build_travel_matrix(caul, cour)
        assigns = match_once(caul, cour, travel)
        if assigns:
            pd.DataFrame(assigns).to_csv(DATA_DIR / "assignments.csv", index=False)
            st.session_state["_last_action"] = "matched"
            st.session_state["_last_msg"] = f"Created {len(assigns)} assignments"
        else:
            st.session_state["_last_action"] = "nomatch"
            st.session_state["_last_msg"] = "No assignments created"
    except Exception as e:
        st.session_state["_last_action"] = "error"
        st.session_state["_last_msg"] = f"Matcher error: {e}"

# ---------- CSS (fixed variable syntax, minimal) ----------
# ---------- CSS (Harry Potter x Codédex Theme, fixed) ----------
CSS = """
<link href="https://fonts.googleapis.com/css2?family=Cinzel+Decorative:wght@400;700&family=Inter:wght@400;600&display=swap" rel="stylesheet">

<style>
:root {
  --bg: #0a0a0d;
  --panel: #121219;
  --muted: #a1a1b2;
  --accent-gold: #e0c068;
  --accent-green: #0faf83;
  --accent-red: #a93b3b;
  --accent-blue: #355c9c;
  --border: rgba(255,255,255,0.08);
}

html, body, [class*="css"] {
  font-family: 'Inter', sans-serif;
  background: var(--bg);
  color: #f0f0f0;
}

/* Headings styled like Hogwarts crests */
h1, h2, h3 {
  font-family: 'Cinzel Decorative', cursive;
  background: linear-gradient(90deg, var(--accent-gold), var(--accent-green), var(--accent-blue));
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  letter-spacing: 0.5px;
}

/* Panel cards */
.panel {
  background: var(--panel);
  border: 1px solid var(--border);
  border-radius: 12px;
  box-shadow: 0 0 24px rgba(224,192,104,0.05);
  padding: 16px;
  transition: all 0.25s ease-in-out;
}
.panel:hover {
  box-shadow: 0 0 24px rgba(224,192,104,0.15);
  transform: scale(1.01);
}

/* KPI tiles (gold glow) */
.kpi {
  background: linear-gradient(180deg, rgba(255,255,255,0.02), rgba(255,255,255,0.01));
  border-radius: 10px;
  border: 1px solid var(--border);
  padding: 12px;
  color: var(--accent-gold);
}

/* Muted and parchment text */
.small-muted {
  font-size: 12px;
  color: var(--muted);
}
.alert-card {
  background: rgba(17,17,23,0.9);
  border-left: 4px solid var(--accent-red);
  border-radius: 6px;
  padding: 10px;
  font-family: 'Lora', serif;
  color: #f0e6d2;
  box-shadow: 0 0 10px rgba(169,59,59,0.3);
}

/* Magical hover glow */
a:hover, .kpi:hover {
  color: var(--accent-gold);
  text-shadow: 0 0 10px rgba(224,192,104,0.4);
}
</style>
"""

st.markdown(CSS, unsafe_allow_html=True)

# ---------- Header ----------
col1, col2 = st.columns([0.85, 0.15])
with col1:
    st.markdown("##  CauldronWatch: The Wizarding Operations Dashboard")
    st.markdown(
        "<div class='small-muted'>Track system potions, detect dark magic, and protect your realm from digital mischief.</div>",
        unsafe_allow_html=True
    )
with col2:
    st.image("https://upload.wikimedia.org/wikipedia/en/d/d3/Hogwartscrest.png", width=80)

st.markdown("<hr style='opacity:0.1;'>", unsafe_allow_html=True)



# ensure data dir exists
if not DATA_DIR.exists():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

EXPECTED_COLS = ["timestamp","cauldron_id","volume","temp","ticket_id","courier","location_lat","location_lon"]

# load demo if no data present
if not DATA_PATH.exists() or DATA_PATH.stat().st_size == 0:
    st.warning("No telemetry available. Load demo or run simulator.")
    if st.button("Load demo dataset", key="btn_load_demo"):
        sample = get_project_root() / "data" / "sample_run.csv"
        if sample.exists():
            pd.read_csv(sample).to_csv(DATA_PATH, index=False)
            st.rerun()
        else:
            st.error("Demo file missing: data/sample_run.csv")

# run detection
df = detect(str(DATA_PATH))
if df is None:
    df = pd.DataFrame(columns=EXPECTED_COLS)
# defensive: ensure expected cols exist
for c in EXPECTED_COLS:
    if c not in df.columns:
        df[c] = None

# coerce timestamp if present
if not df.empty:
    try:
        df["timestamp"] = pd.to_datetime(df["timestamp"])
    except Exception:
        pass

# KPI row
k1, k2, k3, k4 = st.columns(4)
events_per_min = 0
try:
    if not df.empty and df["timestamp"].notna().any():
        span_min = max((df["timestamp"].max() - df["timestamp"].min()).total_seconds() / 60.0, 1.0)
        events_per_min = round(df.shape[0] / span_min, 1)
except Exception:
    events_per_min = 0

active_alerts = 0 if df.empty else df[df["alert"] != "ok"].shape[0]
avg_vol = int(df["volume"].mean()) if not df.empty and df["volume"].notna().any() else 0
anomaly_rate = (active_alerts / df.shape[0]) * 100 if df.shape[0] > 0 else 0

with k1:
    st.markdown(f"<div class='kpi'><div>Events / min</div><div style='font-size:22px'>{events_per_min}</div></div>", unsafe_allow_html=True)
with k2:
    st.markdown(f"<div class='kpi'><div>Active alerts</div><div style='font-size:22px'>{active_alerts}</div></div>", unsafe_allow_html=True)
with k3:
    st.markdown(f"<div class='kpi'><div>Average volume</div><div style='font-size:22px'>{avg_vol}</div></div>", unsafe_allow_html=True)
with k4:
    st.markdown(f"<div class='kpi'><div>Anomaly rate</div><div style='font-size:22px'>{anomaly_rate:.1f}%</div></div>", unsafe_allow_html=True)

st.markdown("<hr style='opacity:0.06'>", unsafe_allow_html=True)

# main layout: charts + map/alerts
left, right = st.columns([2, 1])

with left:
    st.markdown("### Trends")
    if df.empty:
        st.info("No telemetry available. Run the simulator or load demo data.")
    else:
        fig_v = px.line(df.sort_values("timestamp"), x="timestamp", y="volume", title="Volume over time")
        fig_v.update_traces(line=dict(color="#8e44ad"), marker=dict(size=6))
        st.plotly_chart(fig_v, width="stretch")

        fig_t = px.line(df.sort_values("timestamp"), x="timestamp", y="temp", title="Temperature over time")
        fig_t.update_traces(line=dict(color="#ff9f80"))
        st.plotly_chart(fig_t, width="stretch", height=260)

        st.markdown("### Recent distribution")
        fig_hist = px.histogram(df, x="volume", nbins=30, title="Volume distribution")
        st.plotly_chart(fig_hist, width="stretch")

    st.markdown("### Recent feed")
    st.dataframe(df.tail(30).sort_values("timestamp", ascending=False), width="stretch")

with right:
    st.markdown("### Map and alerts")
    if df.empty or df["location_lat"].isna().all():
        st.info("Geolocation not available. Simulator must provide lat/lon.")
    else:
        # checking numeric coords and compute color column
        df["location_lat"] = pd.to_numeric(df["location_lat"], errors="coerce")
        df["location_lon"] = pd.to_numeric(df["location_lon"], errors="coerce")
        mid_lat = float(df["location_lat"].mean())
        mid_lon = float(df["location_lon"].mean())

        def _color_for_alert(a):
            return [220, 53, 69, 160] if str(a).strip().lower() != "ok" else [90, 160, 255, 140]

        df["color"] = df["alert"].apply(_color_for_alert)

        layer = pdk.Layer(
            "ScatterplotLayer",
            data=df,
            get_position='[location_lon, location_lat]',
            get_color="color",
            get_radius=80,
            pickable=True
        )
        view = pdk.ViewState(latitude=mid_lat, longitude=mid_lon, zoom=12, pitch=0)
        deck = pdk.Deck(layers=[layer], initial_view_state=view,
                        tooltip={"text": "Cauldron: {cauldron_id}\nVolume: {volume}\nAlert: {alert}"})
        st.pydeck_chart(deck, width="stretch")

    st.markdown("### Alerts")
    alerts = df[df["alert"] != "ok"] if not df.empty else pd.DataFrame()
    if alerts.empty:
        st.write("No active alerts.")
    else:
        for _, r in alerts.sort_values("timestamp", ascending=False).head(8).iterrows():
            st.markdown(f"<div class='alert-card'><b>Cauldron {r.cauldron_id}</b></div>", unsafe_allow_html=True)
            reasons = []
            if getattr(r, "flag_rule", ""):
                reasons.append(str(r.flag_rule))
            if getattr(r, "flag_model", ""):
                reasons.append(str(r.flag_model))
            # sanitize reasons: remove empty / nan entries and duplicate delimiters
            reasons = [x.strip() for x in reasons if x and x.strip().lower() != "nan"]
            reason_text = "; ".join(reasons) if reasons else "(no reason logged)"
            st.markdown(f"<div class='small-muted'>Why: {reason_text}</div>", unsafe_allow_html=True)
            st.markdown(f"<div style='font-size:13px; color:#d0d6de;'>Volume: {r.volume} | Temp: {r.temp} | Ticket: {r.ticket_id if pd.notna(r.ticket_id) else '—'} | Courier: {r.courier}</div>", unsafe_allow_html=True)
            st.markdown("<hr style='opacity:0.06'>", unsafe_allow_html=True)

# routing/actions
st.markdown("## Routing and actions")
suggestions = suggest_reassign(df)
if suggestions.empty:
    st.write("No reroute suggestions.")
else:
    st.table(suggestions)

# ---------- UI: single canonical action button group (unique keys + callbacks) ----------
c1, c2, c3 = st.columns([1,1,1])

with c1:
    st.button("Insert single test alert", key="btn_insert_test_alert", on_click=_insert_test_alert)

with c2:
    st.button("Clear telemetry", key="btn_clear_telemetry", on_click=_clear_telemetry)

with c3:
    st.button("Run matching (once)", key="btn_run_matching_once", on_click=_run_matching_once)

# immediate feedback
if st.session_state.get("_last_msg"):
    st.markdown(f"<div style='margin-top:8px; color:#bcd;'>{st.session_state['_last_msg']}</div>", unsafe_allow_html=True)

# latest assignments
st.markdown("<hr style='opacity:0.06'>", unsafe_allow_html=True)
st.markdown("### Latest assignments")
assignments_path = DATA_DIR / "assignments.csv"
if assignments_path.exists():
    try:
        assigns_df = pd.read_csv(assignments_path)
        st.dataframe(assigns_df.sort_values("timestamp", ascending=False).head(30), width="stretch")
    except Exception:
        st.info("Unable to read assignments file.")
else:
    st.info("No assignments available. Run the matcher to generate them.")

# footer (instructional)
st.markdown("<div class='small-muted'>Note: for demo runs, execute the simulator with a finite count (example: python src/simulator.py --count 30) and then use the controls above.</div>", unsafe_allow_html=True)
