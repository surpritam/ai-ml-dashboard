# 🔬 AI/ML Research Dashboard

A Streamlit dashboard for tracking the latest trends and research in AI/ML — aggregating live signals from arXiv, Hugging Face, and GitHub into one place.

![Python](https://img.shields.io/badge/Python-3.10+-blue) ![Streamlit](https://img.shields.io/badge/Streamlit-1.46-red) ![License](https://img.shields.io/badge/License-MIT-green)

---

## Overview

The dashboard has five pages, navigated from the sidebar:

| Page | Source | What you get |
|---|---|---|
| **📊 Overview** | All sources | Summary metrics, top picks of the day, 4-week research trend chart, trending keywords, category distribution |
| **📄 arXiv Papers** | arXiv REST API | Latest papers filtered by category and date range |
| **📰 HF Daily Papers** | HuggingFace Daily Papers | Community-curated papers with upvotes and comments |
| **🤗 Hugging Face Hub** | HF Hub SDK | Trending models and spaces by trendingScore |
| **🐙 GitHub Repos** | GitHub Search API | Active AI/ML repositories filtered by recency and stars |

---

## Setup

### 1. Clone and install dependencies

```bash
git clone <your-repo-url>
cd ai_ml_research
pip install -r requirements.txt
```

### 2. (Optional) Add a GitHub token

Without a token, GitHub Search is rate-limited to 10 requests/min. With one, it's 30/min.

```bash
cp .env.example .env
# Edit .env and set GITHUB_TOKEN=ghp_your_token_here
```

Create a token at: https://github.com/settings/tokens (no scopes needed for public repo search)

### 3. Run

```bash
streamlit run app.py
```

Opens at `http://localhost:8501`

---

## Features

- **No API keys required** to start — arXiv and HuggingFace work without auth
- **On-demand refresh** via the "Refresh All" button; data is cached for 5 minutes
- **URL routing** — each page has its own URL (`?page=arxiv`, `?page=github`, etc.), so you can bookmark or share links to specific pages
- **Sidebar filters** — arXiv categories, date range, results per source, GitHub recency, show/hide abstracts
- **Insights Overview** — automatically surfaces the hottest paper, top trending model, and most-starred repo; plus a 4-week research trend line chart and keyword frequency bar chart, all driven by the selected arXiv categories

---

## Project Structure

```
ai_ml_research/
├── app.py                   # Main entry point — routing, sidebar, page rendering
├── config.py                # API URLs, category labels, cache TTL
├── requirements.txt
├── .env                     # GITHUB_TOKEN (not committed)
├── fetchers/
│   ├── arxiv_fetcher.py     # arXiv Atom XML API (no auth)
│   ├── pwc_fetcher.py       # HuggingFace Daily Papers API
│   ├── hf_fetcher.py        # HuggingFace Hub SDK
│   └── github_fetcher.py    # GitHub Search API
└── utils/
    ├── formatting.py        # Card rendering functions
    ├── insights.py          # Data processing for charts (keywords, trends)
    └── error_handling.py    # safe_fetch() wrapper
```

---

## Data Sources

| Source | API | Auth |
|---|---|---|
| arXiv | `https://export.arxiv.org/api/query` (Atom XML) | None |
| HF Daily Papers | `https://huggingface.co/api/daily_papers` | None |
| HuggingFace Hub | HF Hub SDK (`huggingface-hub`) | None |
| GitHub | `https://api.github.com/search/repositories` | Optional token |

---

## Sidebar Controls

| Control | Affects |
|---|---|
| **arXiv Categories** | arXiv page + all Insights charts |
| **Results per source** | Number of cards shown on each source page |
| **Date range (days back)** | arXiv Papers page only |
| **Repos pushed within N days** | GitHub page + GitHub Top Pick on Overview |
| **Show abstracts** | Paper cards on arXiv and HF Daily Papers pages |
