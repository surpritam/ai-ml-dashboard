"""
Data processing functions for the Insights tab.
All functions take already-fetched DataFrames and return analysis-ready DataFrames.
No API calls are made here.
"""
from __future__ import annotations

import re
from collections import Counter
from datetime import datetime
from typing import Optional

import pandas as pd

# ── Stopwords ────────────────────────────────────────────────────────────────
# Common English + domain-specific words that add no signal in title analysis.
_STOPWORDS = {
    # English function words
    "a", "an", "the", "and", "or", "of", "for", "in", "on", "at", "to", "with",
    "from", "by", "is", "are", "was", "were", "be", "been", "being", "have", "has",
    "had", "do", "does", "did", "will", "would", "could", "should", "may", "might",
    "can", "not", "its", "this", "that", "these", "those", "via", "into", "over",
    # Generic research terms that appear in almost every paper title
    "using", "based", "towards", "toward", "without", "through", "approach",
    "method", "methods", "model", "models", "learning", "large", "new", "efficient",
    "deep", "neural", "network", "networks", "language", "image", "text", "data",
    "generative", "pre", "trained", "training", "fine", "tuning", "task", "tasks",
    "improving", "improved", "better", "robust", "understanding", "generation",
    "representation", "alignment", "framework", "scale", "scalable", "beyond",
    "more", "less", "high", "low", "fast", "faster", "first", "multi", "cross",
    "self", "semi", "long", "zero", "shot", "single", "joint", "end", "open",
    "enhanced", "evaluation", "study", "survey", "review", "analysis",
}


def top_keywords(
    df: pd.DataFrame,
    title_col: str = "title",
    n: int = 25,
    extra_stopwords: Optional[set] = None,
) -> pd.DataFrame:
    """
    Extract the top N meaningful words from paper titles.

    Returns a DataFrame with columns: word, count
    (sorted ascending — ready for a horizontal Plotly bar chart).
    """
    if df is None or df.empty or title_col not in df.columns:
        return pd.DataFrame(columns=["word", "count"])

    stopwords = _STOPWORDS | (extra_stopwords or set())
    words: list[str] = []

    for title in df[title_col].dropna():
        tokens = re.sub(r"[^a-zA-Z\s\-]", " ", str(title).lower()).split()
        for tok in tokens:
            clean = tok.strip("-")
            if len(clean) >= 4 and clean not in stopwords:
                words.append(clean)

    counter = Counter(words)
    rows = counter.most_common(n)
    df_out = pd.DataFrame(rows, columns=["word", "count"])
    return df_out.sort_values("count", ascending=True).reset_index(drop=True)


def trend_by_week(df: pd.DataFrame) -> pd.DataFrame:
    """
    Group papers by ISO week and primary arXiv category.

    Returns a DataFrame with columns: week_label, category, count
    (sorted by week chronologically).
    """
    if df is None or df.empty:
        return pd.DataFrame(columns=["week_label", "category", "count"])

    rows = []
    for _, row in df.iterrows():
        pub = str(row.get("published") or "")[:10]
        cats = str(row.get("categories") or "")
        primary_cat = cats.split(",")[0].strip() if cats else "Unknown"

        if len(pub) == 10:
            try:
                dt = datetime.strptime(pub, "%Y-%m-%d")
                # Label: "Week of Feb 10" style
                week_start = dt - __import__("datetime").timedelta(days=dt.weekday())
                week_label = week_start.strftime("%b %d")
                rows.append({"_dt": week_start, "week_label": week_label, "category": primary_cat})
            except ValueError:
                pass

    if not rows:
        return pd.DataFrame(columns=["week_label", "category", "count"])

    df_rows = pd.DataFrame(rows)
    df_grouped = (
        df_rows.groupby(["_dt", "week_label", "category"])
        .size()
        .reset_index(name="count")
        .sort_values("_dt")
    )
    return df_grouped[["week_label", "category", "count"]].reset_index(drop=True)


def category_distribution(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """
    Count papers by primary arXiv category.

    Returns DataFrame with columns: category, count (sorted ascending).
    """
    if df is None or df.empty or "categories" not in df.columns:
        return pd.DataFrame(columns=["category", "count"])

    primary = (
        df["categories"]
        .fillna("")
        .apply(lambda x: x.split(",")[0].strip() if x else "Unknown")
    )
    counts = primary.value_counts().head(n).reset_index()
    counts.columns = ["category", "count"]
    return counts.sort_values("count", ascending=True).reset_index(drop=True)


def task_distribution(df: pd.DataFrame, n: int = 15) -> pd.DataFrame:
    """
    Count HF models by pipeline_tag (task type).

    Returns DataFrame with columns: task, count (sorted ascending).
    """
    if df is None or df.empty or "pipeline_tag" not in df.columns:
        return pd.DataFrame(columns=["task", "count"])

    counts = (
        df["pipeline_tag"]
        .fillna("Unknown")
        .value_counts()
        .head(n)
        .reset_index()
    )
    counts.columns = ["task", "count"]
    return counts.sort_values("count", ascending=True).reset_index(drop=True)


def hot_right_now(df_daily: pd.DataFrame, n: int = 5) -> pd.DataFrame:
    """
    Return the top N papers by upvote count from HF Daily Papers.
    """
    if df_daily is None or df_daily.empty:
        return pd.DataFrame()
    return (
        df_daily
        .sort_values("upvotes", ascending=False)
        .head(n)
        .reset_index(drop=True)
    )
