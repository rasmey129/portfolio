# SmartCart

Multi-store grocery price comparison across Kroger, Target, Publix, and Aldi.

The hard part isn't comparing prices, it's that every store names the same
product differently. SmartCart embeds product names and groups the near-duplicates
so the comparison is actually apples to apples.

## AI components
- **Semantic product matching** — product names are embedded and clustered by
  cosine similarity, so "2% Milk Gallon" and "Reduced Fat 2% Milk - 1 gal" land
  in the same group. Uses `sentence-transformers` when installed, falls back to
  TF-IDF vectors so it runs anywhere.
- **Plain-English search** — type "cheapest gluten free snacks" and an LLM filters
  the catalog. Falls back to keyword search with no API key.

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```

To turn on the better matching and LLM search:
```bash
pip install sentence-transformers anthropic
export ANTHROPIC_API_KEY=sk-...
streamlit run app.py
```

## Deploy (free)
Push to GitHub, then go to share.streamlit.io, point it at `app.py`, and add
`ANTHROPIC_API_KEY` under the app's secrets. You get a public URL to put on the portfolio.

## Plug in real data
Replace `sample_products.csv` with the output of your ETL pipeline. Columns:
`store, raw_name, price, size`. That's the file your S3 export drops into.
