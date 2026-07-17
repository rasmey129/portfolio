# Portfolio Projects

Four working starter apps, one per portfolio card. Each runs locally out of the
box on sample data, and lights up fully when you add your own data and API keys.

| Folder | Project | AI component | Live demo |
|---|---|---|---|
| `smartcart/` | SmartCart | Embedding-based product matching + LLM search | `streamlit run app.py` |
| `price-pipeline/` | Daily Price Pipeline | Anomaly detection + LLM digest, cron-scheduled | `streamlit run app.py` |
| `retail-dashboard/` | Retail Demand Dashboard | Holt-Winters forecast + text-to-SQL | `streamlit run app.py` |
| `southwest-sentiment/` | Airline Sentiment | VADER/RoBERTa + ANOVA + LLM themes | `streamlit run app.py` |

## Honest notes
- The AI code is real and wired correctly. Where I couldn't reach an external
  service (store APIs, the HuggingFace model hub, an LLM key), each app falls
  back to something that still runs, and the README says how to switch the real
  one on. Build and verify the real path before you call any of these "done" in
  an interview.
- Three Streamlit apps deploy free on share.streamlit.io. The pipeline's
  scheduler runs free via GitHub Actions.

## Per project
```bash
cd <folder>
pip install -r requirements.txt
streamlit run app.py     # or: python pipeline.py / python analyze.py
```
