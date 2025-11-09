import pandas as pd, random, datetime, os
os.makedirs('data', exist_ok=True)
rows=[]
for i in range(60):
    rows.append({
        "timestamp": (datetime.datetime.now() - datetime.timedelta(seconds=(60-i)*2)).isoformat(),
        "cauldron_id": f"C{random.randint(1,10)}",
        "volume": int(random.gauss(300,70)) if random.random()>0.15 else random.randint(8,60),
        "temp": int(random.gauss(60,10)),
        "ticket_id": None if random.random()<0.08 else f"T-{random.randint(1000,9999)}",
        "courier": random.choice(["Witch A","Witch B","Witch C","Wizard D"]),
        "location_lat": 32.778 + random.uniform(-0.01,0.01),
        "location_lon": -96.798 + random.uniform(-0.01,0.01)
    })
pd.DataFrame(rows).to_csv("data/sample_run.csv", index=False)
pd.read_csv("data/sample_run.csv").to_csv("data/live_potions.csv", index=False)
print("? Created data/sample_run.csv and copied to data/live_potions.csv")
