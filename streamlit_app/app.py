"""Dashboard for the market monitor. Start the API first: uvicorn main:app --reload"""
import pandas as pd
import requests
import streamlit as st

API = "http://127.0.0.1:8000"


def get(path, params=None):
    """Calls the API and returns the JSON, or None if it fails."""
    try:
        response = requests.get(API + path, params=params, timeout=30)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as error:
        st.error(f"Could not reach {path}: {error}")
        return None


st.set_page_config(page_title="Anomaly Finderz", layout="wide")
st.title("Market concentration in road construction")

nace = st.sidebar.selectbox("NACE", ["42", "42.11", "42.99"])
min_delta = st.sidebar.slider("Minimum HHI increase", 0, 1000, 0, step=50)

# Key figures
overview = get("/overview", {"nace": nace})
if overview:
    df = pd.DataFrame(overview)
    df["year"] = df["year"].astype(str)
    latest = df.iloc[-1]
    col1, col2, col3 = st.columns(3)
    col1.metric("HHI " + str(latest["year"]), int(latest["hhi"]))
    col2.metric("CR3", f'{latest["cr3"]} %')
    col3.metric("Largest company", latest["largest"])
    col3.caption(f'{latest["largest_share"]} % market share')

    st.subheader("National HHI per year")
    st.line_chart(df.set_index("year")["hhi"])

# Flags
flags = get("/flags", {"nace": nace, "min_delta": min_delta})
st.subheader("Flags")
if flags:
    table = pd.DataFrame(flags)
    columns = ["year", "flag_type", "municipality_no", "entity_name", "hhi_before", "hhi_after", "delta", "severity"]
    st.dataframe(table[[c for c in columns if c in table.columns]], use_container_width=True)
else:
    st.write("No flags.")

# Check against ground truth
st.subheader("Check against ground truth")
evaluation = get("/evaluation", {"nace": nace})
if evaluation:
    st.text(evaluation["text"])