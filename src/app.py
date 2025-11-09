# src/app.py
import streamlit as st
import pandas as pd
import datetime, random
from src.anomaly import detect, resolve_data_path, get_project_root
from src.routing import suggest_reassign
from pathlib import Path

st.set_page_config(layout="wide", page_title="CauldronWatch Dashboard")
st.title("🧪 CauldronWatch — Potion Flow Monitoring")

data_path = resolve_data_path()
st.caption(f"Data file: {data_path}")

if not data_path.exists() or data_path.stat().st_size == 0:
    st.warning("No live telemetry found. You can run the simulator or load the demo dataset.")
    if st.button("Load demo dataset (for judges)"):
        sample = get_project_root() / "data" / "sample_run.csv"
        if sample.exists():
            pd.read_csv(sample).to_csv(data_path, index=False)
            st.success("Demo dataset loaded successfully! Refresh or click 'Detect Now'.")
        else:
            st.error("Demo file missing — please include data/sample_run.csv in repo.")

df = detect(str(data_path))

st.subheader("Live Feed (latest 25 records)")
st.dataframe(df.tail(25), use_container_width=True)

alerts = df[df["alert"] != "ok"] if df is not None and not df.empty else pd.DataFrame()
st.subheader("⚠️ Alerts")
if alerts.empty:
    st.success("All cauldrons are healthy — no alerts.")
else:
    for _, r in alerts.iterrows():
        st.error(f"Cauldron {r.cauldron_id} — Alert: {r.alert}")
        st.write(f"Volume: {r.volume} | Temp: {r.temp} | Courier: {r.courier} | Ticket: {r.ticket_id}")
        st.info(f"Z-Scores → Volume: {r.vol_z:.2f}, Temp: {r.temp_z:.2f}")

st.subheader("📦 Routing Suggestions")
suggestions = suggest_reassign(df)
if suggestions.empty:
    st.write("No rerouting needed.")
else:
    st.table(suggestions)

st.markdown("---")
st.subheader("Demo Controls")
col1, col2 = st.columns(2)
with col1:
    if st.button("Simulate Single Alert"):
        row = {
            "timestamp": datetime.datetime.now().isoformat(),
            "cauldron_id": "C1",
            "volume": random.randint(8, 60),
            "temp": random.randint(10, 25),
            "ticket_id": None,
            "courier": "Witch A",
            "location_lat": 32.778,
            "location_lon": -96.798
        }
        pd.DataFrame([row]).to_csv(data_path, mode='a', header=False, index=False)
        st.success("Simulated alert appended!")
with col2:
    if st.button("Clear Data"):
        pd.DataFrame(columns=["timestamp","cauldron_id","volume","temp","ticket_id","courier","location_lat","location_lon"]).to_csv(data_path, index=False)
        st.warning("Data cleared — ready for a new simulation.")
