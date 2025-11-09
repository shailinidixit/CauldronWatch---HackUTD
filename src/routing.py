# src/routing.py
import pandas as pd

def suggest_reassign(df):
    if df is None or df.empty:
        return pd.DataFrame(columns=["cauldron", "current", "suggested_courier"])

    for col in ["courier", "cauldron_id", "alert"]:
        if col not in df.columns:
            return pd.DataFrame(columns=["cauldron", "current", "suggested_courier"])

    alerts = df[df["alert"] != "ok"]
    if alerts.empty:
        return pd.DataFrame(columns=["cauldron", "current", "suggested_courier"])

    loads = df.groupby("courier").size().to_dict()
    default = min(loads, key=loads.get) if loads else "Witch B"

    suggestions = []
    for _, r in alerts.iterrows():
        suggestions.append({
            "cauldron": r["cauldron_id"],
            "current": r["courier"],
            "suggested_courier": default
        })
    return pd.DataFrame(suggestions)
