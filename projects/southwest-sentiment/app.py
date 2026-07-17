"""Live view of the sentiment analysis."""
import pandas as pd
import plotly.express as px
import streamlit as st
from scipy import stats
from analyze import score_vader, score_transformer, label, themes, DATA

st.set_page_config(page_title="Airline Sentiment", page_icon="✈️", layout="wide")
st.title("✈️ Airline Sentiment Analysis")

df = pd.read_csv(DATA)
df["vader"] = score_vader(df["text"])
rob = score_transformer(df["text"])
df["score"] = rob if rob is not None else df["vader"]
df["sentiment"] = df["score"].apply(label)
st.caption("Scoring backend: " + ("RoBERTa transformer" if rob is not None else "VADER (fallback)"))

pct = (df.groupby("period")["sentiment"]
       .apply(lambda s: (s == "positive").mean() * 100).round(1)).reset_index(name="pct_positive")
c1, c2 = st.columns(2)
c1.metric("Positive sentiment shift",
          f"{pct['pct_positive'].iloc[-1]:.0f}%",
          f"{pct['pct_positive'].iloc[-1] - pct['pct_positive'].iloc[0]:+.0f} pts")
f, p = stats.f_oneway(*[g["score"].values for _, g in df.groupby("period")])
c2.metric("ANOVA across periods", f"p = {p:.3f}",
          "significant" if p < 0.05 else "not significant")

st.plotly_chart(px.line(pct, x="period", y="pct_positive", markers=True,
                        title="% positive posts by period"), use_container_width=True)
st.plotly_chart(px.histogram(df, x="sentiment", color="period", barmode="group",
                             title="Sentiment breakdown by period"), use_container_width=True)

st.subheader("Top complaint themes")
st.write(themes(df[df["sentiment"] == "negative"]["text"].tolist()))
