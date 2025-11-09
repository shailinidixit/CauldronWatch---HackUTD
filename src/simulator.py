# src/simulator.py
import pandas as pd
import random, time, datetime, os

def simulate_potions(filepath="data/live_potions.csv", interval=2):
    os.makedirs(os.path.dirname(filepath), exist_ok=True)

    # create header if missing
    if not os.path.exists(filepath):
        pd.DataFrame(columns=["timestamp","cauldron_id","volume","temp","ticket_id","courier","location_lat","location_lon"]).to_csv(filepath, index=False)

    couriers = ["Witch A", "Witch B", "Witch C", "Wizard D"]

    while True:
        row = {
            "timestamp": datetime.datetime.now().isoformat(),
            "cauldron_id": f"C{random.randint(1, 10)}",
            "volume": int(random.gauss(300, 70)) if random.random() > 0.15 else random.randint(8, 60),
            "temp": int(random.gauss(60, 10)),
            "ticket_id": None if random.random() < 0.1 else f"T-{random.randint(1000,9999)}",
            "courier": random.choice(couriers),
            "location_lat": 32.778 + random.uniform(-0.01, 0.01),
            "location_lon": -96.798 + random.uniform(-0.01, 0.01)
        }
        df = pd.DataFrame([row])
        df.to_csv(filepath, mode="a", header=False, index=False)
        print("Generated:", row)
        time.sleep(interval)

if __name__ == "__main__":
    simulate_potions()
