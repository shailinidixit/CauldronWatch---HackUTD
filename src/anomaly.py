# src/anomaly.py
from pathlib import Path
import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest

# expected CSV filename under the project data/ folder
DATA_FILENAME = "live_potions.csv"

def get_project_root():
    # src is inside project_root/src 
    return Path(__file__).resolve().parent.parent

def resolve_data_path(path=None):
    """
    Resolving a data path reliably:
    - If absolute path passed -> use 
    - If relative path passed -> resolve relative to project root
    - If None -> default to project_root/data/live_potions.csv
    """
    project_root = get_project_root()
    if path:
        p = Path(path)
        if not p.is_absolute():
            p = (project_root / Path(path)).resolve()
    else:
        p = (project_root / "data" / DATA_FILENAME).resolve()
    return p

def load_recent(path=None, n=500):
    p = resolve_data_path(path)
    # if file does not exist, return empty dataframe with expected cols
    cols = ["timestamp","cauldron_id","volume","temp","ticket_id","courier","location_lat","location_lon"]
    if not p.exists():  
        return pd.DataFrame(columns=cols)
    df = pd.read_csv(p)
    return df.tail(n).copy()

def rule_flags(df):
    if df is None or df.empty:
        return df
    df = df.copy()
    df["flag_rule"] = ""
    df.loc[df["ticket_id"].isna(), "flag_rule"] += "MissingTicket"
    df.loc[df["volume"] < 100, "flag_rule"] += "LowVolume; "
    df.loc[df["temp"] < 25, "flag_rule"] += "LowTemp; "
    return df

def model_flags(df):
    if df is None or df.empty or df.shape[0] < 20:
        if df is None:
            return df
        df["flag_model"] = ""
        return df
    df = df.copy()
    X = df[["volume","temp"]].fillna(0)
    iso = IsolationForest(contamination=0.03, random_state=42)
    labels = iso.fit_predict(X)
    df["flag_model"] = np.where(labels == -1, "ModelAnomaly; ", "")
    return df

def explain_zscore(df):
    if df is None or df.empty:
        return df
    df = df.copy()
    df["vol_z"] = (df["volume"] - df["volume"].mean()) / (df["volume"].std(ddof=0) if df["volume"].std(ddof=0) != 0 else 1)
    df["temp_z"] = (df["temp"] - df["temp"].mean()) / (df["temp"].std(ddof=0) if df["temp"].std(ddof=0) != 0 else 1)
    return df

def detect(path=None):
    """
    Returns dataframe with detection columns
    """
    df = load_recent(path)
    df = rule_flags(df)
    df = model_flags(df)
    df = explain_zscore(df)
    if df is None or df.empty:
        return df
    df["alert"] = (df["flag_rule"].fillna("") + df["flag_model"].fillna("")).str.strip().replace("", "ok")
    return df

if __name__ == "__main__":
    print("Project root:", get_project_root())
    print("Data path:", resolve_data_path())
    print(detect().tail(5))

