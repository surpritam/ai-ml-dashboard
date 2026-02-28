"""
Fetches daily AI papers from the Hugging Face daily papers feed.
This replaces the old Papers With Code API which was shut down when
PwC was acquired by Hugging Face.
Endpoint: https://huggingface.co/api/daily_papers
"""
from __future__ import annotations

import pandas as pd
import requests


HF_DAILY_PAPERS_URL = "https://huggingface.co/api/daily_papers"


def fetch_pwc_papers(page_size: int = 20) -> pd.DataFrame:
    """
    Fetch today's AI papers from Hugging Face Daily Papers.

    Returns a DataFrame with columns:
        title, authors, abstract, published, paper_url, upvotes, num_comments,
        ai_keywords, project_page
    """
    try:
        resp = requests.get(
            HF_DAILY_PAPERS_URL,
            headers={"User-Agent": "ai-ml-dashboard/1.0"},
            timeout=15,
        )
        resp.raise_for_status()
        items = resp.json()

        rows = []
        for item in items[:page_size]:
            paper = item.get("paper", {})
            arxiv_id = paper.get("id", "")
            authors = [a.get("name", "") for a in paper.get("authors", [])]
            keywords = paper.get("ai_keywords") or []

            rows.append({
                "title": item.get("title") or paper.get("title", ""),
                "authors": ", ".join(authors[:6]),  # cap at 6 for display
                "abstract": item.get("summary") or paper.get("summary", ""),
                "published": (paper.get("publishedAt") or "")[:10],
                "paper_url": f"https://huggingface.co/papers/{arxiv_id}" if arxiv_id else "",
                "upvotes": paper.get("upvotes", 0) or 0,
                "num_comments": item.get("numComments", 0) or 0,
                "ai_keywords": ", ".join(keywords[:6]),
                "project_page": paper.get("projectPage") or "",
            })
        return pd.DataFrame(rows)

    except Exception as e:
        raise RuntimeError(f"HF Daily Papers fetch failed: {e}") from e
