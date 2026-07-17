# Retail Demand Dashboard

Interactive dashboard for retail sales: an overview, a demand forecast per
category, and a plain-English query box.

## Features
- **Overview** — revenue by category and total units over time.
- **Forecast** — 14-day demand forecast per category using Holt-Winters
  (additive trend + weekly seasonality).
- **Ask the data** — type a question in plain English; an LLM writes the SQL,
  it runs against the sales table, and you get the answer. Only SELECT is
  allowed. Example queries work even without an API key.

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```
For the plain-English query box: `pip install anthropic` and
`export ANTHROPIC_API_KEY=sk-...`

## Deploy (free)
Push to GitHub, deploy on share.streamlit.io pointing at `app.py`, add
`ANTHROPIC_API_KEY` to the app secrets. Public URL for the portfolio.

## Plug in real data
Replace `sales.csv` with your own. Columns: `date, category, units, revenue`.
The forecast and SQL features adapt automatically.
