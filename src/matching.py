# src/matching.py
"""
Greedy matching for CauldronWatch.
"""
import time
import logging
from typing import List, Dict
import pandas as pd
import numpy as np
import sys
from math import radians, cos, sin, asin, sqrt

STOP = False

def _signal_handler(sig, frame):
    global STOP
    STOP = True
    logging.info("Graceful shutdown requested.")

# ---- utils
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

def haversine_km(lat1, lon1, lat2, lon2):
    if pd.isna(lat1) or pd.isna(lon1) or pd.isna(lat2) or pd.isna(lon2):
        return 999.0
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
    dlon = lon2 - lon1
    dlat = lat2 - lat1
    a = sin(dlat/2)**2 + cos(lat1)*cos(lat2)*sin(dlon/2)**2
    c = 2*asin(sqrt(a))
    return 6371 * c

def score_pair(crow, courrow, travel_km):
    priority = int(crow.get("priority", 0))
    volume = float(crow.get("volume", 0))
    capacity = float(courrow.get("capacity", 1))
    travel_min = travel_km / 40.0 * 60.0 if travel_km < 900 else 9999
    fit = max(0, min(capacity, volume))
    score = priority * 100 + fit * 1.0 - travel_min * 2.0
    return score

def ensure_schema(cauldrons: pd.DataFrame, couriers: pd.DataFrame):
    caul = cauldrons.copy()
    if "cauldron_id" in caul.columns:
        caul = caul.rename(columns={"cauldron_id": "id"})
    if "id" not in caul.columns:
        caul["id"] = caul.index.astype(str)
    if "priority" not in caul.columns:
        caul["priority"] = 1
    if "volume" not in caul.columns:
        caul["volume"] = 0
    cour = couriers.copy()
    if "id" not in cour.columns and "courier" in cour.columns:
        cour = cour.rename(columns={"courier": "id"})
    if "id" not in cour.columns:
        cour["id"] = cour.index.astype(str)
    if "capacity" not in cour.columns:
        cour["capacity"] = 10
    if "available" not in cour.columns:
        cour["available"] = True
    return caul, cour

def build_travel_matrix(caul, cour):
    cols = list(caul["id"].astype(str))
    idx = list(cour["id"].astype(str))
    mat = pd.DataFrame(index=idx, columns=cols, dtype=float)
    for ci, crow in caul.iterrows():
        for ri, r in cour.iterrows():
            lat1 = r.get("location_lat", np.nan)
            lon1 = r.get("location_lon", np.nan)
            lat2 = crow.get("location_lat", np.nan)
            lon2 = crow.get("location_lon", np.nan)
            km = haversine_km(lat1, lon1, lat2, lon2)
            if np.isclose(km, 999.0):
                km = float(np.random.randint(1, 20))
            mat.at[r["id"], crow["id"]] = km
    return mat

def match_once(cauldrons: pd.DataFrame, couriers: pd.DataFrame, travel_matrix: pd.DataFrame):
    caul, cour = ensure_schema(cauldrons, couriers)
    assignments = []
    caul = caul.sort_values(by=["priority", "volume"], ascending=[False, False]).reset_index(drop=True)
    for _, crow in caul.iterrows():
        best_score = -np.inf
        best_idx = None
        for idx, courrow in cour.iterrows():
            if courrow.get("available", True) is False:
                continue
            if float(courrow.get("capacity", 0)) <= 0:
                continue
            travel_km = travel_matrix.loc[courrow["id"], crow["id"]] if (courrow["id"] in travel_matrix.index and crow["id"] in travel_matrix.columns) else 999.0
            s = score_pair(crow, courrow, travel_km)
            if s > best_score:
                best_score = s
                best_idx = idx
        if best_idx is not None:
            chosen = cour.loc[best_idx]
            pickup_vol = min(float(crow.get("volume", 0)), float(chosen.get("capacity", 0)))
            assign = {
                "courier_id": chosen["id"],
                "cauldron_id": crow["id"],
                "pickup_volume": pickup_vol,
                "eta_min": float(travel_matrix.loc[chosen["id"], crow["id"]]) / 40.0 * 60.0 if (chosen["id"] in travel_matrix.index and crow["id"] in travel_matrix.columns) else None,
                "score": best_score,
                "timestamp": time.time()
            }
            assignments.append(assign)
            cour.at[best_idx, "capacity"] = float(cour.at[best_idx, "capacity"]) - pickup_vol
            if cour.at[best_idx, "capacity"] <= 0:
                cour.at[best_idx, "available"] = False
    return assignments

# Loop runner (safe signal registration only when run as main) ----
def match_loop(read_cauldrons_fn, read_couriers_fn, get_travel_matrix_fn, output_assignments_fn, interval=5):
    global STOP
    logging.info("Starting matching loop (interval=%s seconds)", interval)
    while not STOP:
        try:
            cauldrons = read_cauldrons_fn()
            couriers = read_couriers_fn()
            travel_matrix = get_travel_matrix_fn(cauldrons, couriers)
            assignments = match_once(cauldrons, couriers, travel_matrix)
            if assignments:
                output_assignments_fn(assignments)
                logging.info("Produced %d assignments", len(assignments))
            else:
                logging.debug("No assignments produced this cycle.")
        except Exception as e:
            logging.exception("Error in match loop: %s", e)
        time.sleep(interval)
    logging.info("Match loop terminated.")

# ---- CLI wiring ----
if __name__ == "__main__":
    # register signals only when module executed directly (main thread)
    try:
        import signal
        signal.signal(signal.SIGINT, _signal_handler)
        signal.signal(signal.SIGTERM, _signal_handler)
    except Exception as e:
        logging.warning("Could not register signal handlers: %s", e)

    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--once", action="store_true", help="Run one matching cycle and exit")
    parser.add_argument("--interval", type=int, default=5, help="Loop interval in seconds")
    args = parser.parse_args()

    def read_cauldrons():
        df = pd.read_csv("data/live_potions.csv")
        if "priority" not in df.columns:
            df["priority"] = 1
        if "cauldron_id" not in df.columns and "id" not in df.columns:
            df["cauldron_id"] = df.index.astype(str)
        return df

    def read_couriers():
        try:
            df = pd.read_csv("data/couriers.csv")
        except FileNotFoundError:
            try:
                tel = pd.read_csv("data/live_potions.csv")
                uniq = sorted(tel["courier"].dropna().unique().tolist())
            except Exception:
                uniq = ["Witch A", "Witch B"]
            df = pd.DataFrame([{"id":u, "capacity":10, "available":True, "location_lat":np.nan, "location_lon":np.nan} for u in uniq])
        return df

    def get_travel_matrix(cauldrons, couriers):
        return build_travel_matrix(cauldrons, couriers)

    def output_assignments(assignments):
        out = pd.DataFrame(assignments)
        out.to_csv("data/assignments.csv", index=False)
        print(out.to_string(index=False))

    if args.once:
        caul = read_cauldrons(); cour = read_couriers(); mat = get_travel_matrix(caul, cour)
        out = match_once(caul, cour, mat)
        output_assignments(out)
        sys.exit(0)
    else:
        match_loop(read_cauldrons, read_couriers, get_travel_matrix, output_assignments, interval=args.interval)
