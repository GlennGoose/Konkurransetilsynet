"""Dashboard for the market monitor.

It doesn't calculate anything itself, it only shows what the API returns.
Start the API first in another terminal: uvicorn main:app --reload
Then run: streamlit run streamlit_app/app.py """
from pathlib import Path

import pandas as pd
import requests
import streamlit as st

API = "http://127.0.0.1:8000"
SENSITIVITY_FILE = Path(__file__).resolve().parent.parent / "output" / "sensitivity.csv"
DOMINANCE = "PERSISTENT_DOMINANCE"
KEY = ["year", "flag_type", "municipality_no"]


def get(path, params=None):
    """Calls the API and returns the JSON.
    If the API isn't running or returns an error, we show a red message
    and return None."""
    try:
        response = requests.get(API + path, params=params, timeout=30)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as error:
        st.error(f"Could not reach {path}: {error}")
        return None


def load_robustness():
    """Reads output/sensitivity.csv (python -m analysis.sensitivity). None if it has not been run."""
    if not SENSITIVITY_FILE.exists():
        return None
    table = pd.read_csv(SENSITIVITY_FILE, dtype={"municipality_no": str}).fillna({"municipality_no": ""})
    table["robustness"] = table["verdict"] + " (" + (table["share"] * 100).round().astype(int).astype(str) + " %)"
    return table[KEY + ["robustness"]]


st.set_page_config(page_title="Anomaly Finderz", layout="wide")
st.title("Market concentration in road construction")

# Choices in the sidebar for the app. 42 includes both 42.11 and 42.99
nace = st.sidebar.selectbox("NACE", ["42", "42.11", "42.99"])
MIN_DELTA = st.sidebar.slider("Minimum HHI increase", 0, 1000, 0)

# Key figures for the latest year
overview = get("/overview", {"nace": nace})
if overview:
    df = pd.DataFrame(overview)
    # As text, so the chart shows 2023 instead of 2,023.0
    df["year"] = df["year"].astype(str) # text, so the axis shows 2025 and not 2,025
    latest = df.iloc[-1]
    col1, col2, col3 = st.columns(3)
    col1.metric("HHI " + str(latest["year"]), int(latest["hhi"]))
    col2.metric("CR3", f'{latest["cr3"]} %')
    col3.metric("Largest company", latest["largest"])
    col3.caption(f'{latest["largest_share"]} % market share')

    st.subheader("National HHI per year")
    st.line_chart(df.set_index("year")["hhi"])
    st.caption("Below 1,000 the market is generally regarded as unconcentrated (EU merger guidelines).")

# Flags, most serious first. The slider hides the small increases
flags = get("/flags", {"nace": nace})
st.subheader("Flags")
if flags:
    table = pd.DataFrame(flags)
    table = table[(table["flag_type"] == "PERSISTENT_DOMINANCE") | (table["delta"] >= MIN_DELTA)]
    robustness = load_robustness()
    if robustness is not None:
        table = table.merge(robustness, on=KEY, how="left")
    columns = ["year", "flag_type", "municipality_no", "entity_name",
               "hhi_before", "hhi_after", "delta", "severity", "robustness"]
    st.dataframe(table[[c for c in columns if c in table.columns]], width = "stretch")
else:
    st.write("No flags.")

# Ownership changes between years, so you can see what might be behind a flag
events = get("/events")
st.subheader("Events")
if events:
    st.dataframe(pd.DataFrame(events), width="stretch")
else:
    st.write("No events.")

# Only meaningful for the synthetic data, since real data has no answer key
st.subheader("Check against ground truth")
if nace == "42.99":
    st.caption("The planted events are in NACE 42.11 companies, so this check applies to NACE 42 and 42.11.")
else:
    evaluation = get("/evaluation", {"nace": nace})
    if evaluation:
        st.text(evaluation["text"])
