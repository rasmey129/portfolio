"""
TuneSleuth - upload an ECU datalog, get a fuel-trim diagnosis.

How it works:
  1. Parse the log (CSV) and validate the channels.
  2. Rule-based analysis: fuel trims sliced by airflow band. WHERE a lean
     condition lives is the diagnostic signal --
       - lean at low MAF, correcting at load  -> unmetered air (vacuum/exhaust
         leak upstream of the A/F sensor)
       - lean everywhere, scales with airflow -> MAF underreporting
       - lean at high load only               -> fuel delivery (pump/filter/injectors)
  3. An LLM turns the findings into a plain-English explanation and next steps
     (templated fallback with no API key).

Channels expected: time_s, rpm, throttle_pct, maf_g_s, afr, stft_pct, ltft_pct
"""
import os
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="TuneSleuth", page_icon="🔧", layout="wide")

REQUIRED = ["rpm", "maf_g_s", "afr", "stft_pct", "ltft_pct"]
LTFT_WARN = 8.0    # % - worth investigating
LTFT_HIGH = 12.0   # % - actionable problem (P0171 territory)
BANDS = [(0, 8, "idle / low airflow"), (8, 18, "cruise / mid airflow"),
         (18, 999, "load / high airflow")]


def analyze(df):
    """Slice trims by airflow band and pattern-match the lean signature."""
    total = df["stft_pct"] + df["ltft_pct"]
    bands = []
    for lo, hi, name in BANDS:
        seg = df[(df["maf_g_s"] >= lo) & (df["maf_g_s"] < hi)]
        if len(seg) < 20:
            continue
        bands.append({
            "band": name, "samples": len(seg),
            "ltft": seg["ltft_pct"].mean(),
            "stft": seg["stft_pct"].mean(),
            "total_trim": (seg["stft_pct"] + seg["ltft_pct"]).mean(),
            "afr": seg["afr"].mean(),
        })
    b = {x["band"].split(" /")[0]: x for x in bands}

    findings, verdict = [], "healthy"
    max_trim = max((x["total_trim"] for x in bands), default=0)
    if max_trim >= LTFT_HIGH:
        verdict = "lean condition"
    elif max_trim >= LTFT_WARN:
        verdict = "borderline lean"

    if verdict != "healthy":
        idle = b.get("idle", {}).get("total_trim", 0)
        cruise = b.get("cruise", {}).get("total_trim", 0)
        load = b.get("load", {}).get("total_trim", 0)

        if idle >= LTFT_HIGH and load < LTFT_WARN:
            findings.append(("Unmetered air (most likely)",
                "Trims are high at idle/low airflow but correct under load. "
                "Classic signature of a vacuum or exhaust leak upstream of the "
                "A/F sensor - at low flow, leaked air is a large fraction of "
                "total airflow; at high flow it becomes negligible. On a header "
                "car, check the header-to-collector flanges and gaskets first."))
            if load >= LTFT_WARN * 0.6:
                findings.append(("Secondary: fuel delivery",
                    "Load trims aren't fully clean; worth logging fuel pressure "
                    "during a pull to rule out pump/filter."))
        elif idle >= LTFT_WARN and load >= LTFT_WARN:
            findings.append(("MAF underreporting (most likely)",
                "Trims are elevated across all airflow bands, which points at "
                "the airflow measurement itself rather than a leak. Inspect/clean "
                "the MAF sensor; compare MAF g/s against expected values for "
                "your intake."))
        elif load >= LTFT_WARN and idle < LTFT_WARN:
            findings.append(("Fuel delivery (most likely)",
                "Trims are fine at idle but go lean under load - the system "
                "can't supply enough fuel at high demand. Log fuel pressure "
                "during a pull; suspect pump, filter, or undersized injectors."))
        else:
            findings.append(("Mixed signature",
                "Trims are elevated but don't match a single clean pattern. "
                "Log additional channels (fuel pressure, intake temps) to narrow it."))

    wot = df[df.get("throttle_pct", pd.Series(0, index=df.index)) > 70]
    if len(wot) > 10 and wot["afr"].mean() > 13.2:
        findings.append(("WOT AFR lean",
            f"Average wide-open-throttle AFR is {wot['afr'].mean():.1f}, leaner "
            "than the ~12.2-12.8 target for a tuned NA car. Do not do repeated "
            "pulls until resolved - knock risk."))

    return verdict, bands, findings


def explain(verdict, bands, findings):
    key = os.environ.get("ANTHROPIC_API_KEY")
    if key and findings:
        try:
            import anthropic
            client = anthropic.Anthropic(api_key=key)
            facts = "\n".join(f"{f[0]}: {f[1]}" for f in findings)
            band_txt = "\n".join(f"{x['band']}: total trim {x['total_trim']:+.1f}%, "
                                 f"AFR {x['afr']:.1f}" for x in bands)
            msg = client.messages.create(
                model="claude-haiku-4-5-20251001",
                max_tokens=400,
                messages=[{"role": "user", "content":
                    "You're explaining an ECU datalog diagnosis to a car owner. "
                    f"Verdict: {verdict}.\nBands:\n{band_txt}\nFindings:\n{facts}\n"
                    "Write 3-4 sentences: what's wrong, why the data says so, "
                    "and the first thing to check."}],
            )
            return msg.content[0].text.strip()
        except Exception:
            pass
    return None


# ---------- UI ----------
st.title("🔧 TuneSleuth")
st.caption("Upload an ECU datalog and get a fuel-trim diagnosis with the reasoning shown.")

up = st.file_uploader("Datalog CSV", type="csv")
col1, col2 = st.columns(2)
use_lean = col1.button("Try sample: lean condition (P0171)")
use_healthy = col2.button("Try sample: healthy baseline")

df = None
here = os.path.dirname(__file__)
if up is not None:
    df = pd.read_csv(up)
elif use_lean:
    df = pd.read_csv(os.path.join(here, "sample_lean.csv"))
elif use_healthy:
    df = pd.read_csv(os.path.join(here, "sample_healthy.csv"))

if df is None:
    st.info("Upload a log or try a sample. Expected columns: "
            "time_s, rpm, throttle_pct, maf_g_s, afr, stft_pct, ltft_pct")
    st.stop()

missing = [c for c in REQUIRED if c not in df.columns]
if missing:
    st.error(f"Missing channels: {', '.join(missing)}")
    st.stop()

verdict, bands, findings = analyze(df)

icon = {"healthy": "✅", "borderline lean": "⚠️", "lean condition": "🚨"}[verdict]
st.subheader(f"{icon} Verdict: {verdict}")

llm = explain(verdict, bands, findings)
if llm:
    st.info(llm)

c = st.columns(len(bands))
for col, x in zip(c, bands):
    col.metric(x["band"], f"{x['total_trim']:+.1f}%",
               f"AFR {x['afr']:.1f}", delta_color="off")

if findings:
    st.subheader("Findings")
    for title, body in findings:
        with st.container(border=True):
            st.markdown(f"**{title}**")
            st.write(body)
else:
    st.success("Trims are within normal range across all airflow bands.")

st.subheader("Charts")
df["total_trim"] = df["stft_pct"] + df["ltft_pct"]
tab1, tab2, tab3 = st.tabs(["Trim vs airflow", "Trims over time", "AFR vs RPM"])
with tab1:
    fig = px.scatter(df, x="maf_g_s", y="total_trim", color="rpm",
                     labels={"maf_g_s": "MAF (g/s)", "total_trim": "STFT+LTFT (%)"},
                     title="Total fuel trim vs airflow - a leak shows as high trim at low MAF")
    fig.add_hline(y=LTFT_HIGH, line_dash="dash", line_color="red")
    st.plotly_chart(fig, use_container_width=True)
with tab2:
    fig = go.Figure()
    fig.add_scatter(x=df["time_s"], y=df["ltft_pct"], name="LTFT %")
    fig.add_scatter(x=df["time_s"], y=df["stft_pct"], name="STFT %")
    fig.update_layout(title="Fuel trims over the log", xaxis_title="time (s)")
    st.plotly_chart(fig, use_container_width=True)
with tab3:
    fig = px.scatter(df, x="rpm", y="afr", color="throttle_pct",
                     title="AFR vs RPM (color = throttle %)")
    st.plotly_chart(fig, use_container_width=True)
