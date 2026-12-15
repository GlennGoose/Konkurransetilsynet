"""Dashboard for the market monitor. Start the API first: uvicorn main:app --reload"""
from pathlib import Path

import pandas as pd
import requests
import streamlit as st

API = "http://127.0.0.1:8000"
SENSITIVITY_FILE = Path(__file__).resolve().parent.parent / "output" / "sensitivity.csv"
DOMINANCE = "PERSISTENT_DOMINANCE"
KEY = ["year", "flag_type", "municipality_no"]


def get(path, params=None):
    """Calls the API and returns the JSON, or None if it fails."""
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

nace = st.sidebar.selectbox("NACE", ["42", "42.11", "42.99"])

# Key figures
overview = get("/overview", {"nace": nace})
if overview:
    df = pd.DataFrame(overview)
    latest = df.iloc[-1]
    col1, col2, col3 = st.columns(3)
    col1.metric("HHI " + str(latest["year"]), int(latest["hhi"]))
    col2.metric("CR3", f'{latest["cr3"]} %')
    col3.metric("Largest company", latest["largest"], f'{latest["largest_share"]} %')

    st.subheader("National HHI per year")
    df["year"] = df["year"].astype(str)  # text, so the axis shows 2025 and not 2,025
    st.line_chart(df.set_index("year")["hhi"])
    st.caption("Below 1,000 the market is generally regarded as unconcentrated (EU merger guidelines).")

# Flags. All flags are fetched once and filtered here, so the filters below always work.
flags = get("/flags", {"nace": nace})
st.subheader("Flags")
if flags:
    table = pd.DataFrame(flags)
    table["municipality_no"] = table["municipality_no"].fillna("").astype(str)

    types = sorted(table["flag_type"].unique())
    chosen = st.sidebar.multiselect("Flag type", types, default=types)
    min_delta = st.sidebar.slider("Minimum HHI increase", 0, 1000, 0, step=50)
    st.sidebar.caption("The slider applies to the increase flags. Dominance flags have no increase and are always shown.")

    shown = table[table["flag_type"].isin(chosen)]
    is_dominance = shown["flag_type"] == DOMINANCE
    shown = shown[is_dominance | (shown["delta"] >= min_delta)]

    # How many of 81 settings (distance, speed, catchment, thresholds) also give this flag
    robustness = load_robustness()
    if robustness is not None:
        shown = shown.merge(robustness, how="left", on=KEY)
        shown["robustness"] = shown["robustness"].fillna("not tested")

    st.caption(f"{len(shown)} of {len(table)} flags shown")
    columns = ["year", "flag_type", "municipality_no", "entity_name", "explanation",
               "hhi_before", "hhi_after", "delta", "severity", "robustness"]
    st.dataframe(shown[[c for c in columns if c in shown.columns]], use_container_width=True)

    with st.expander("Why was each flag raised? (evidence)"):
        for _, row in shown.iterrows():
            st.markdown(f"**{row['year']} · {row['entity_name']} · {row['flag_type']}**  \n{row['explanation']}")
            for line in row.get("evidence") or []:
                st.markdown(f"- {line}")
    if robustness is None:
        st.info("No robustness column yet. Run: python -m analysis.sensitivity")
else:
    st.write("No flags.")

# Check against ground truth
st.subheader("Check against ground truth")
evaluation = get("/evaluation", {"nace": nace})
if evaluation:
    st.text(evaluation["text"])