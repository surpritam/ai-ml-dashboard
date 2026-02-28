from __future__ import annotations

from datetime import datetime, timedelta
from typing import Optional

import pandas as pd
import requests

from config import GITHUB_API_BASE, GITHUB_TOKEN


def _build_headers() -> dict:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "ai-ml-dashboard/1.0",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {GITHUB_TOKEN}"
    return headers


def fetch_github_repos(
    per_page: int = 20,
    pushed_within_days: int = 30,
    sort: str = "stars",
    order: str = "desc",
) -> pd.DataFrame:
    """
    Fetch trending AI/ML repositories from GitHub Search API.

    Returns a DataFrame with columns:
        name, full_name, description, stars, forks, language,
        topics, html_url, pushed_at, created_at, open_issues
    """
    cutoff = (datetime.now(tz=None) - timedelta(days=pushed_within_days)).strftime("%Y-%m-%d")
    # Build query as a plain string — requests handles URL-encoding via params dict
    query = (
        f"machine learning OR deep learning OR LLM OR transformer "
        f"pushed:>{cutoff} stars:>50"
    )
    url = f"{GITHUB_API_BASE}/search/repositories"
    params = {
        "q": query,
        "sort": sort,
        "order": order,
        "per_page": min(per_page, 50),
    }

    try:
        resp = requests.get(url, headers=_build_headers(), params=params, timeout=15)
        if resp.status_code == 403:
            raise RuntimeError(
                "GitHub rate limit exceeded. Add a GITHUB_TOKEN to .env to increase limits."
            )
        resp.raise_for_status()
        data = resp.json()

        if "message" in data:
            raise RuntimeError(f"GitHub API error: {data['message']}")

        items = data.get("items", [])
        rows = []
        for item in items:
            rows.append({
                "name": item.get("name", ""),
                "full_name": item.get("full_name", ""),
                "description": item.get("description") or "",
                "stars": item.get("stargazers_count", 0),
                "forks": item.get("forks_count", 0),
                "language": item.get("language") or "Unknown",
                "topics": ", ".join((item.get("topics") or [])[:8]),
                "html_url": item.get("html_url", ""),
                "pushed_at": (item.get("pushed_at") or "")[:10],
                "created_at": (item.get("created_at") or "")[:10],
                "open_issues": item.get("open_issues_count", 0),
            })
        return pd.DataFrame(rows)

    except RuntimeError:
        raise
    except Exception as e:
        raise RuntimeError(f"GitHub fetch failed: {e}") from e
