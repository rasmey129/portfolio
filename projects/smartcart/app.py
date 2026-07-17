"""
SmartCart - multi-store grocery price comparison.

AI components:
  1. Semantic product matching. The same item is named differently at each
     store, so we embed every product name and cluster near-duplicates so
     prices line up correctly. Uses sentence-transformers if available, and
     falls back to TF-IDF vectors so it still runs anywhere.
  2. Plain-English search. Type "cheapest gluten free snacks" and an LLM turns
     it into a filter. Falls back to keyword matching with no API key.
"""
import os
import numpy as np
import pandas as pd
import streamlit as st
from sklearn.metrics.pairwise import cosine_similarity

st.set_page_config(page_title="SmartCart", page_icon="🛒", layout="wide")

DATA = os.path.join(os.path.dirname(__file__), "sample_products.csv")


# ---------- embeddings (with fallback) ----------
@st.cache_resource
def get_embedder():
    """Return (embed_fn, backend_name, threshold). Prefer real embeddings."""
    try:
        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer("all-MiniLM-L6-v2")
        return lambda names: model.encode(list(names)), "sentence-transformers (MiniLM)", 0.55
    except Exception:
        from sklearn.feature_extraction.text import TfidfVectorizer
        vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4))

        def embed(names):
            return vec.fit_transform(list(names)).toarray()

        return embed, "TF-IDF char n-grams (fallback)", 0.45


def match_products(df, embed, threshold):
    """Group rows that refer to the same product into a shared product_id."""
    vecs = embed(df["raw_name"])
    sim = cosine_similarity(vecs)
    n = len(df)
    product_id = [-1] * n
    current = 0
    for i in range(n):
        if product_id[i] != -1:
            continue
        product_id[i] = current
        for j in range(i + 1, n):
            if product_id[j] == -1 and sim[i, j] >= threshold:
                product_id[j] = current
        current += 1
    df = df.copy()
    df["product_id"] = product_id
    # human-readable label = the shortest name in the group
    labels = df.groupby("product_id")["raw_name"].apply(lambda s: min(s, key=len))
    df["product"] = df["product_id"].map(labels)
    return df


# ---------- LLM search (with fallback) ----------
def llm_filter(query, products):
    """Return the subset of product labels that match a natural-language query."""
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        q = query.lower()
        return [p for p in products if any(w in p.lower() for w in q.split())]
    try:
        import anthropic
        client = anthropic.Anthropic(api_key=key)
        listing = "\n".join(f"- {p}" for p in products)
        msg = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=400,
            messages=[{
                "role": "user",
                "content": (
                    f"From this product list, return only the ones matching the "
                    f"request '{query}'. One per line, exact text, no extras.\n\n{listing}"
                ),
            }],
        )
        picked = {l.strip("- ").strip() for l in msg.content[0].text.splitlines() if l.strip()}
        return [p for p in products if p in picked] or products
    except Exception as e:
        st.warning(f"LLM search unavailable ({e}); showing keyword matches.")
        q = query.lower()
        return [p for p in products if any(w in p.lower() for w in q.split())]


# ---------- app ----------
st.title("🛒 SmartCart")
st.caption("Compare grocery prices across Kroger, Target, Publix, and Aldi.")

raw = pd.read_csv(DATA)
embed, backend, threshold = get_embedder()
df = match_products(raw, embed, threshold)
st.caption(f"Matching products with: {backend}")

query = st.text_input("Search", placeholder="e.g. cheapest gluten free snacks, or just 'milk'")

products = sorted(df["product"].unique())
if query:
    products = llm_filter(query, products)

for product in products:
    rows = df[df["product"] == product].sort_values("price")
    cheapest = rows.iloc[0]
    most = rows.iloc[-1]
    save = most["price"] - cheapest["price"]
    with st.container(border=True):
        c1, c2 = st.columns([3, 1])
        c1.subheader(product)
        c2.metric("Cheapest", f"${cheapest['price']:.2f}", f"-${save:.2f} vs priciest",
                  delta_color="inverse")
        show = rows[["store", "raw_name", "price"]].rename(
            columns={"raw_name": "listed as", "price": "price ($)"})
        st.dataframe(show, hide_index=True, use_container_width=True)

if not products:
    st.info("No products matched that search.")
