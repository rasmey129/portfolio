# Ras — Portfolio

Everything in one repo: the portfolio site plus the four projects it showcases.

```
index.html                      the portfolio site (static, no build step)
demo/smartcart.html             in-browser SmartCart demo (works on GitHub Pages)
demo/tunesleuth.html            in-browser TuneSleuth demo (upload a log, fully client-side)
projects/
  smartcart/                    full app: embeddings matching + LLM search
  price-pipeline/               scheduled pipeline: anomaly detection + LLM digest
  retail-dashboard/             forecasting + text-to-SQL dashboard
  southwest-sentiment/          VADER/RoBERTa + ANOVA + LLM themes
  tunesleuth/                   datalog diagnosis: trims by airflow band + LLM explanations
```

## Deploy, in order

**1. Fill placeholders in `index.html`** — search for `YOUR_` and replace:
`YOUR_EMAIL`, `YOUR_GITHUB` (several spots), `YOUR_LINKEDIN`, `YOUR_RESUME.pdf`
(drop your resume PDF in the root, or delete that button).

**2. Push this whole folder to GitHub** as a repo named `portfolio`
(or `yourusername.github.io` to get the cleaner URL):
```bash
git init && git add -A && git commit -m "portfolio"
git remote add origin https://github.com/YOURUSERNAME/portfolio.git
git push -u origin main
```

**3. Turn on GitHub Pages** — repo Settings → Pages → deploy from `main`, root.
Your site is live, and the SmartCart demo link already works because it's
client-side.

**4. Deploy the Streamlit apps** (free, share.streamlit.io) — one app each for
`projects/smartcart/app.py`, `projects/retail-dashboard/app.py`,
`projects/southwest-sentiment/app.py`, `projects/tunesleuth/app.py`. Add `ANTHROPIC_API_KEY` in each app's
secrets to turn on the LLM features. Then replace the remaining
`YOUR_..._URL` placeholders in `index.html` with the URLs you get.

**5. Turn on the pipeline schedule** — the workflow in
`projects/price-pipeline/.github/workflows/pipeline.yml` needs to sit at the
repo root to run: `mkdir -p .github/workflows && cp projects/price-pipeline/.github/workflows/pipeline.yml .github/workflows/`.
Add repo secrets `DATABASE_URL` (free Postgres from Supabase) and
`ANTHROPIC_API_KEY`. It runs daily at 11:00 UTC.

## Before interviews
Each project runs on sample data with graceful fallbacks (TF-IDF instead of
embeddings, VADER instead of RoBERTa, keyword search instead of LLM). Install
the real path per each project's README and verify it works before claiming it.
The per-project READMEs also say exactly where your real data plugs in.
