# Daily Price Pipeline

An automated pipeline that ingests grocery prices on a schedule, flags unusual
moves, and writes a plain-English digest. No manual runs.

## What each run does
1. **Ingest** the day's prices (sample generator included; swap in your real API calls).
2. **Store** them in a `prices` table (SQLite by default, Postgres via `DATABASE_URL`).
3. **Detect anomalies** — flags any price that moved far from its recent history
   using a rolling z-score.
4. **Digest** — an LLM writes a short summary of what changed (templated fallback
   with no API key).

## Run locally
```bash
pip install -r requirements.txt
python pipeline.py        # run once
streamlit run app.py      # view the results
```

## Scheduling
`.github/workflows/pipeline.yml` runs `pipeline.py` daily at 11:00 UTC via cron,
and can be triggered by hand from the Actions tab. It's free on public repos.

## Production storage
Set repo secrets `DATABASE_URL` (a Supabase/RDS Postgres string) and
`ANTHROPIC_API_KEY`. With `DATABASE_URL` set, the pipeline writes to Postgres
instead of SQLite, which is what you'd point the live viewer at.

## Plug in real data
Replace the body of `ingest_today()` with your Kroger/Target API calls. Keep the
returned columns as `day, product, price` and everything downstream just works.
