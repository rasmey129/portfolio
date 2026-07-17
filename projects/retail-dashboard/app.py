"""
Retail Demand Dashboard.

  - Overview of sales by category.
  - Demand forecast per category (Holt-Winters with weekly seasonality).
  - Ask-the-data: type a question in plain English, an LLM writes the SQL,
    it runs against the sales table, and you see the answer. Only SELECT
    statements are allowed. Falls back to example queries with no API key.
"""
import os
import sqlite3
import pandas as pd
import plotly.express as px
import streamlit as st
from statsmodels.tsa.holtwinters import ExponentialSmoothing

st.set_page_config(page_title="Retail Demand", page_icon="📊", layout="wide")
DATA = os.path.join(os.path.dirname(__file__), "sales.csv")


@st.cache_data
def load():
    df = pd.read_csv(DATA, parse_dates=["date"])
    return df


@st.cache_resource
def make_db(_df):
    conn = sqlite3.connect(":memory:", check_same_thread=False)
    _df.assign(date=_df["date"].dt.strftime("%Y-%m-%d")).to_sql(
        "sales", conn, index=False, if_exists="replace")
    return conn


def forecast(series, horizon=14):
    s = series.asfreq("D").interpolate()
    model = ExponentialSmoothing(s, trend="add", seasonal="add", seasonal_periods=7)
    fit = model.fit()
    return fit.forecast(horizon)


def run_sql(conn, sql):
    if not sql.lower().lstrip().startswith("select"):
        raise ValueError("Only SELECT queries are allowed.")
    return pd.read_sql(sql, conn)


def to_sql(question):
    """Turn a question into SQL. Schema: sales(date, category, units, revenue)."""
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        return None
    import anthropic
    client = anthropic.Anthropic(api_key=key)
    msg = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=300,
        messages=[{"role": "user", "content": (
            "SQLite table sales(date TEXT 'YYYY-MM-DD', category TEXT, units INT, "
            "revenue REAL). Write one SELECT query answering the question. "
            f"Return only SQL, no markdown.\n\nQuestion: {question}")}],
    )
    return msg.content[0].text.strip().strip("`").replace("sql\n", "")


df = load()
conn = make_db(df)

st.title("📊 Retail Demand Dashboard")

tab1, tab2, tab3 = st.tabs(["Overview", "Forecast", "Ask the data"])

with tab1:
    by_cat = df.groupby("category", as_index=False)["revenue"].sum().sort_values("revenue")
    st.plotly_chart(px.bar(by_cat, x="revenue", y="category", orientation="h",
                           title="Total revenue by category"), use_container_width=True)
    daily = df.groupby("date", as_index=False)["units"].sum()
    st.plotly_chart(px.line(daily, x="date", y="units", title="Total units sold per day"),
                    use_container_width=True)

with tab2:
    cat = st.selectbox("Category", sorted(df["category"].unique()))
    series = df[df["category"] == cat].set_index("date")["units"].sort_index()
    fc = forecast(series)
    hist = series.reset_index().rename(columns={"units": "value"}); hist["kind"] = "actual"
    pred = fc.reset_index(); pred.columns = ["date", "value"]; pred["kind"] = "forecast"
    chart = pd.concat([hist, pred])
    st.plotly_chart(px.line(chart, x="date", y="value", color="kind",
                            title=f"{cat}: 14-day demand forecast"), use_container_width=True)
    st.metric("Forecast avg daily units (next 14d)", f"{fc.mean():.0f}",
              f"{(fc.mean() - series.tail(14).mean()):+.0f} vs last 14d")

with tab3:
    st.caption("Schema: sales(date, category, units, revenue)")
    examples = {
        "Top category by revenue":
            "SELECT category, SUM(revenue) rev FROM sales GROUP BY category ORDER BY rev DESC LIMIT 1",
        "Weekend vs weekday units":
            "SELECT CASE WHEN strftime('%w', date) IN ('0','6') THEN 'weekend' ELSE 'weekday' END day_type, "
            "AVG(units) avg_units FROM sales GROUP BY day_type",
        "Best sales day for Produce":
            "SELECT date, units FROM sales WHERE category='Produce' ORDER BY units DESC LIMIT 1",
    }
    q = st.text_input("Ask in plain English",
                      placeholder="which category sells best on weekends?")
    sql = None
    if q:
        sql = to_sql(q)
        if sql is None:
            st.info("No ANTHROPIC_API_KEY set, so plain-English questions are off. "
                    "Try an example below.")
    cols = st.columns(len(examples))
    for col, (label, ex_sql) in zip(cols, examples.items()):
        if col.button(label):
            sql = ex_sql
    if sql:
        st.code(sql, language="sql")
        try:
            st.dataframe(run_sql(conn, sql), hide_index=True, use_container_width=True)
        except Exception as e:
            st.error(f"Query failed: {e}")
