# TuneSleuth

Upload an ECU datalog, get a fuel-trim diagnosis with the reasoning shown.

Born from diagnosing a real P0171 lean condition on a tuned Toyota 86: the key
insight is that *where* a lean condition lives identifies its cause.

## The diagnostic logic
Fuel trims (STFT+LTFT) are sliced by airflow band:

| Pattern | Likely cause |
|---|---|
| High trims at idle, correcting at load | Unmetered air — vacuum/exhaust leak upstream of the A/F sensor |
| High trims across all bands | MAF underreporting |
| Clean at idle, lean under load | Fuel delivery — pump, filter, injectors |

Plus a WOT AFR check (target ~12.2–12.8 for a tuned NA car; leaner = knock risk).

## AI component
An LLM turns the findings into a plain-English explanation and next steps.
Falls back to the rule-based text with no API key.

## Run
```bash
pip install -r requirements.txt
streamlit run app.py
```
Two sample logs included: `sample_healthy.csv` and `sample_lean.csv` (the leak
signature). Expected channels: `time_s, rpm, throttle_pct, maf_g_s, afr,
stft_pct, ltft_pct` — map your logger's column names to these.

There's also a fully client-side version at `demo/tunesleuth.html` in the
portfolio — same band analysis in JS, logs never leave the browser.
