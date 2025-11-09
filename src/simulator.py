# src/simulator.py
import pandas as pd
import random
import time
import datetime
import os
import argparse
import sys

OUT = "data/live_potions.csv"
os.makedirs(os.path.dirname(OUT), exist_ok=True)

cauldrons = [f"C{n}" for n in range(1,11)]
couriers = ["Witch A","Witch B","Witch C","Wizard D"]

def new_row(attack=False):
    c = random.choice(cauldrons)
    vol = max(0, int(random.gauss(300,70)))
    temp = int(random.gauss(60,10))
    if attack and random.random() < 0.7:
        # create an attack-style anomaly
        vol = random.randint(10,60)
        temp = random.randint(10,25)
        ticket = None
    else:
        ticket = random.choice([f"T{random.randint(1,50)}", None, None, None])
    lat = 32.778 + random.uniform(-0.01,0.01)
    lon = -96.798 + random.uniform(-0.01,0.01)
    return {
        "timestamp": datetime.datetime.now().isoformat(),
        "cauldron_id": c,
        "volume": vol,
        "temp": temp,
        "ticket_id": ticket,
        "courier": random.choice(couriers),
        "location_lat": lat,
        "location_lon": lon
    }

attack_mode = ("attack" in sys.argv)

# file has header
if not os.path.exists(OUT):
    pd.DataFrame(columns=["timestamp","cauldron_id","volume","temp","ticket_id","courier","location_lat","location_lon"]).to_csv(OUT, index=False)

print("Simulator starting. attack_mode =", attack_mode)
parser = argparse.ArgumentParser()
parser.add_argument("--count", type=int, default=100, help="number of rows to generate before exit")
args, _ = parser.parse_known_args()

# write couriers file once
couriers_df = pd.DataFrame([
    {"id":"Witch A", "capacity":15, "available":True, "location_lat":32.776, "location_lon":-96.8},
    {"id":"Witch B", "capacity":12, "available":True, "location_lat":32.78, "location_lon":-96.79},
    {"id":"Witch C", "capacity":10, "available":True, "location_lat":32.77, "location_lon":-96.79},
    {"id":"Wizard D", "capacity":18, "available":True, "location_lat":32.775, "location_lon":-96.795},
])
couriers_df.to_csv("data/couriers.csv", index=False)

# loop with count
i = 0
while i < args.count:
    row = new_row(attack=attack_mode)
    pd.DataFrame([row]).to_csv(OUT, mode='a', header=False, index=False)
    print("Wrote:", row)
    i += 1
    time.sleep(2)
print("Simulator completed (count reached).")