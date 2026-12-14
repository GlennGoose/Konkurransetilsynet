"""Dashboard for the market monitor.

It doesn't calculate anything itself, it only shows what the API returns.
Start the API first in another terminal: uvicorn main:app --reload
Then run: streamlit run streamlit_app/app.py """
import pandas as pd
import requests
import streamlit as st

API = "http://127.0.0.1:8000"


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


st.set_page_config(page_title="Anomaly Finderz", layout="wide")
st.title("Market concentration in road construction")

# Choices in the sidebar for the app. 42 includes both 42.11 and 42.99
nace = st.sidebar.selectbox("NACE", ["42", "42.11", "42.99"])
min_delta = st.sidebar.slider("Minimum HHI increase", 0, 1000, 0, step=50)

# Key figures for the latest year
overview = get("/overview", {"nace": nace})
if overview:
    df = pd.DataFrame(overview)
    # As text, so the chart shows 2023 instead of 2,023.0
    df["year"] = df["year"].astype(str)
    latest = df.iloc[-1]
    col1, col2, col3 = st.columns(3)
    col1.metric("HHI " + str(latest["year"]), int(latest["hhi"]))
    col2.metric("CR3", f'{latest["cr3"]} %')
    col3.metric("Largest company", latest["largest"])
    col3.caption(f'{latest["largest_share"]} % market share')

    st.subheader("National HHI per year")
    st.line_chart(df.set_index("year")["hhi"])

# Flags, most serious first. The slider hides the small increases
flags = get("/flags", {"nace": nace})
st.subheader("Flags")
if flags:
    table = pd.DataFrame(flags)
    table = table[table["delta"] >= min_delta]
    columns = ["year", "flag_type", "municipality_no", "entity_name",
               "hhi_before", "hhi_after", "delta", "severity"]
    st.dataframe(table[[c for c in columns if c in table.columns]], use_container_width=True)
else:
    st.write("No flags.")

# Ownership changes between years, so you can see what might be behind a flag
events = get("/events", {"nace": nace})
st.subheader("Events")
if events:
    st.dataframe(pd.DataFrame(events), use_container_width=True)
else:
    st.write("No events.")

# Only meaningful for the synthetic data, since real data has no answer key
st.subheader("Check against ground truth")
evaluation = get("/evaluation", {"nace": nace})
if evaluation:
    st.text(evaluation["text"])