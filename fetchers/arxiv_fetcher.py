from __future__ import annotations

import xml.etree.ElementTree as ET
from datetime import datetime
from typing import Optional

import pandas as pd
import requests

from config import ARXIV_BASE_URL, ARXIV_ATOM_NS


def _parse_atom_feed(xml_text: str) -> list[dict]:
    """Parse the arXiv Atom XML feed into a list of paper dicts."""
    ns = ARXIV_ATOM_NS
    root = ET.fromstring(xml_text)
    papers = []
    for entry in root.findall(f"{{{ns}}}entry"):
        # Title
        title_el = entry.find(f"{{{ns}}}title")
        title = " ".join((title_el.text or "").split()) if title_el is not None else ""

        # Authors
        author_names = [
            (name_el.text or "").strip()
            for author_el in entry.findall(f"{{{ns}}}author")
            for name_el in author_el.findall(f"{{{ns}}}name")
            if name_el.text
        ]
        authors = ", ".join(author_names)

        # Abstract (summary)
        summary_el = entry.find(f"{{{ns}}}summary")
        abstract = " ".join((summary_el.text or "").split()) if summary_el is not None else ""

        # Published date
        pub_el = entry.find(f"{{{ns}}}published")
        published_str = (pub_el.text or "").strip() if pub_el is not None else ""
        try:
            published = datetime.fromisoformat(published_str.replace("Z", "+00:00"))
        except ValueError:
            published = None

        # Link (abs URL) — prefer the HTML abstract link
        link = ""
        for link_el in entry.findall(f"{{{ns}}}link"):
            rel = link_el.get("rel", "")
            href = link_el.get("href", "")
            if rel == "alternate" or not link:
                link = href

        # Categories
        categories = ", ".join(
            cat_el.get("term", "")
            for cat_el in entry.findall("{http://arxiv.org/schemas/atom}primary_category")
        )
        if not categories:
            categories = ", ".join(
                cat_el.get("term", "")
                for cat_el in entry.findall(f"{{{ns}}}category")
            )

        # arXiv ID from <id> element
        id_el = entry.find(f"{{{ns}}}id")
        arxiv_id = (id_el.text or "").split("/abs/")[-1].strip() if id_el is not None else ""

        papers.append({
            "title": title,
            "authors": authors,
            "abstract": abstract,
            "published": published,
            "link": link,
            "categories": categories,
            "arxiv_id": arxiv_id,
        })
    return papers


def fetch_arxiv_papers(
    categories: list[str],
    max_results: int = 20,
    date_from: Optional[str] = None,  # "YYYYMMDD" or None
    date_to: Optional[str] = None,    # "YYYYMMDD" or None
) -> pd.DataFrame:
    """
    Fetch latest papers from arXiv for the given category list.

    When both date_from and date_to are given, uses arXiv's native
    submittedDate:[YYYYMMDD0000 TO YYYYMMDD2359] server-side filter so
    results are spread across the requested window rather than collapsed
    to the most recent days.

    Returns a DataFrame with columns:
        title, authors, abstract, published, link, categories, arxiv_id

    Raises RuntimeError on HTTP or parse failure.
    """
    if not categories:
        return pd.DataFrame(columns=["title", "authors", "abstract", "published", "link", "categories", "arxiv_id"])

    cat_query = " OR ".join(f"cat:{cat}" for cat in categories)

    if date_from and date_to:
        # Server-side date range — exact window, no over-fetch needed
        search_query = f"({cat_query}) AND submittedDate:[{date_from}0000 TO {date_to}2359]"
        fetch_count = max_results
    else:
        # No upper bound — over-fetch and trim client-side
        search_query = cat_query
        fetch_count = min(max_results * 3, 300)

    params = {
        "search_query": search_query,
        "sortBy": "submittedDate",
        "sortOrder": "descending",
        "max_results": fetch_count,
    }

    try:
        resp = requests.get(ARXIV_BASE_URL, params=params, timeout=20)
        resp.raise_for_status()
        papers = _parse_atom_feed(resp.text)

        # Client-side date filtering (only when date_to not used server-side)
        if date_from and not date_to:
            try:
                cutoff = datetime.strptime(date_from, "%Y%m%d").replace(tzinfo=None)
                papers = [
                    p for p in papers
                    if p["published"] is not None
                    and p["published"].replace(tzinfo=None) >= cutoff
                ]
            except ValueError:
                pass  # bad date_from format — skip filtering
            papers = papers[:max_results]

        df = pd.DataFrame(papers)
        if not df.empty and "published" in df.columns:
            # Format datetime for display
            df["published"] = df["published"].apply(
                lambda x: x.strftime("%Y-%m-%d") if x is not None else ""
            )
        return df

    except RuntimeError:
        raise
    except Exception as e:
        raise RuntimeError(f"arXiv fetch failed: {e}") from e
