"""
Live view of the price pipeline. Reads the prices the scheduled job has
written and shows the latest digest, flagged anomalies, and price history.
"""
import os
import sqlite3
import pandas as pd
import plotly.express as px
import streamlit as st
from pipeline import detect_anomalies, write_digest, DB_PATH

st.set_page_config(page_title="Price Pipeline", page_icon="📈", layout="wide")
st.title("📈 Daily Price Pipeline")
st.caption("Prices ingested on a schedule, with anomaly detection and an auto-written digest.")

if not os.path.exists(DB_PATH):
    st.warning("No data yet. Run `python pipeline.py` a few times to populate it.")
    st.stop()

conn = sqlite3.connect(DB_PATH)
df = pd.read_sql("SELECT * FROM prices", conn)
df["day"] = pd.to_datetime(df["day"])
latest = df["day"].max().date()

flags = detect_anomalies(conn, latest)
st.subheader("Today's digest")
st.info(write_digest(latest.isoformat(), flags))

if flags:
    st.subheader("Flagged anomalies")
    st.dataframe(pd.DataFrame(flags), hide_index=True, use_container_width=True)

st.subheader("Price history")
product = st.selectbox("Product", sorted(df["product"].unique()))
hist = df[df["product"] == product].sort_values("day")
fig = px.line(hist, x="day", y="price", markers=True, title=f"{product} price over time")
st.plotly_chart(fig, use_container_width=True)
conn.close()
