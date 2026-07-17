# Airline Sentiment Analysis

Tracks how customer sentiment moved across airline posts and tests whether the
change is real.

## What it does
- Scores each post with **VADER**, and with a **RoBERTa transformer** if
  `transformers` is installed (falls back to VADER-only otherwise).
- Reports the **share of positive posts per period** and the overall shift.
- Runs a **one-way ANOVA** to test whether sentiment differs across periods.
- Uses an **LLM to summarize the top complaint themes** (keyword-frequency fallback).

## Run
```bash
pip install -r requirements.txt
python analyze.py        # prints the full breakdown
streamlit run app.py     # interactive view
```
For transformer scoring: `pip install transformers torch`
For LLM themes: `pip install anthropic && export ANTHROPIC_API_KEY=sk-...`

## Plug in real data
Replace `sample_posts.csv` with your scraped posts. Columns: `period, text`.
This is where your 2,754 Reddit/Kaggle posts go.
