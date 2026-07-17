"""
Southwest Airlines sentiment analysis.

  - Scores each post with VADER, and with a RoBERTa transformer if available
    (falls back to VADER-only so it runs anywhere).
  - Reports the share of positive posts per period and the overall shift.
  - One-way ANOVA tests whether sentiment really differs across periods.
  - An LLM summarizes the top complaint themes (frequency-based fallback).
"""
import os
import pandas as pd
from scipy import stats
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

DATA = os.path.join(os.path.dirname(__file__), "sample_posts.csv")


def score_vader(texts):
    an = SentimentIntensityAnalyzer()
    return [an.polarity_scores(t)["compound"] for t in texts]


def score_transformer(texts):
    """RoBERTa sentiment if transformers is installed and the model is reachable."""
    try:
        from transformers import pipeline
        clf = pipeline("sentiment-analysis",
                       model="cardiffnlp/twitter-roberta-base-sentiment-latest")
        out = clf(list(texts))
        # map POSITIVE/NEGATIVE/NEUTRAL to a signed score
        sign = {"positive": 1, "neutral": 0, "negative": -1}
        return [sign.get(o["label"].lower(), 0) * o["score"] for o in out]
    except Exception:
        return None


def label(score):
    return "positive" if score >= 0.05 else "negative" if score <= -0.05 else "neutral"


def themes(neg_texts):
    key = os.environ.get("ANTHROPIC_API_KEY")
    if key:
        try:
            import anthropic
            client = anthropic.Anthropic(api_key=key)
            sample = "\n".join(f"- {t}" for t in neg_texts[:50])
            msg = client.messages.create(
                model="claude-haiku-4-5-20251001",
                max_tokens=300,
                messages=[{"role": "user", "content":
                    f"List the top 4 complaint themes in these airline posts, "
                    f"one short phrase each:\n{sample}"}],
            )
            return msg.content[0].text.strip()
        except Exception as e:
            print(f"LLM themes unavailable ({e}); using keyword frequency.")
    # fallback: simple keyword frequency
    words = pd.Series(" ".join(neg_texts).lower().split())
    stop = set("the a an and to my of i was on for at no then they it me again".split())
    top = words[~words.isin(stop)].value_counts().head(6)
    return "Frequent terms: " + ", ".join(top.index)


def main():
    df = pd.read_csv(DATA)
    df["vader"] = score_vader(df["text"])
    rob = score_transformer(df["text"])
    df["score"] = rob if rob is not None else df["vader"]
    print("Scoring backend:", "RoBERTa transformer" if rob is not None else "VADER (fallback)")

    df["sentiment"] = df["score"].apply(label)

    pct_pos = (df.groupby("period")["sentiment"]
               .apply(lambda s: (s == "positive").mean() * 100).round(1))
    print("\n% positive by period:")
    print(pct_pos.to_string())
    print(f"\nShift: {pct_pos.iloc[0]:.0f}% -> {pct_pos.iloc[-1]:.0f}% positive")

    groups = [g["score"].values for _, g in df.groupby("period")]
    f, p = stats.f_oneway(*groups)
    print(f"\nOne-way ANOVA across periods: F={f:.2f}, p={p:.4f} "
          f"({'significant' if p < 0.05 else 'not significant'} at 0.05)")

    print("\nTop complaint themes:")
    print(themes(df[df["sentiment"] == "negative"]["text"].tolist()))


if __name__ == "__main__":
    main()
