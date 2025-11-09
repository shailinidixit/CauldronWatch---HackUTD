# src/routing.py
import pandas as pd

def suggest_reassign(df):
    """
    This code does three things -
    - Finds alerts in df (rows where alert != "ok")
    - Chooses the least-busy courier based on current load (row counts)
    - Returns a DataFrame with suggested reassignments
    """
    if df is None or df.empty:
        return pd.DataFrame(columns=["cauldron", "current", "suggested_courier"])

    for col in ["courier", "cauldron_id", "alert"]:
        if col not in df.columns:
            return pd.DataFrame(columns=["cauldron", "current", "suggested_courier"])

    alerts = df[df["alert"] != "ok"]
    if alerts.empty:
        return pd.DataFrame(columns=["cauldron", "current", "suggested_courier"])

    # compute current loads
    loads = df.groupby("courier").size().to_dict()
    # If there are no couriers in the data (edge case), pick a default
    if not loads:
        default = "Witch B"
    else:
        # pick courier with smallest load
        default = min(loads, key=loads.get)

    suggestions = []
    for _, r in alerts.iterrows():
        suggestions.append({
            "cauldron": r["cauldron_id"],
            "current": r["courier"],
            "suggested_courier": default
        })

    return pd.DataFrame(suggestions)
