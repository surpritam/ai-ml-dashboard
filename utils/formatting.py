from __future__ import annotations

import pandas as pd
import streamlit as st


def render_paper_card(row: pd.Series, show_abstract: bool = True) -> None:
    """Render a single paper (arXiv or PWC) as a Streamlit card."""
    link = row.get("link") or row.get("paper_url") or ""
    title = row.get("title", "Untitled")

    with st.container(border=True):
        if link:
            st.markdown(f"**[{title}]({link})**")
        else:
            st.markdown(f"**{title}**")

        col1, col2 = st.columns([3, 1])
        with col1:
            authors = row.get("authors", "")
            if authors:
                st.caption(f"Authors: {authors}")
        with col2:
            pub = _fmt_date(row.get("published"))
            if pub:
                st.caption(f"Published: {pub}")

        # GitHub link for PWC papers
        github_url = row.get("github_url", "")
        stars = row.get("stars", 0)
        if github_url:
            star_label = f" ({_fmt_large_number(stars)} stars)" if stars else ""
            st.caption(f"Code: [{github_url}]({github_url}){star_label}")

        # Conference badge
        conference = row.get("conference", "")
        if conference:
            st.caption(f"Venue: {conference}")

        if show_abstract:
            abstract = row.get("abstract", "")
            if abstract:
                with st.expander("Abstract"):
                    st.write(abstract)


def render_daily_paper_card(row: pd.Series, show_abstract: bool = True) -> None:
    """Render a single HF Daily Paper as a card."""
    title = row.get("title", "Untitled")
    paper_url = row.get("paper_url", "")

    with st.container(border=True):
        if paper_url:
            st.markdown(f"**[{title}]({paper_url})**")
        else:
            st.markdown(f"**{title}**")

        col1, col2 = st.columns([3, 1])
        with col1:
            authors = row.get("authors", "")
            if authors:
                st.caption(f"Authors: {authors}")
        with col2:
            pub = _fmt_date(row.get("published"))
            if pub:
                st.caption(f"Published: {pub}")

        # Inline stat line — never truncates
        upvotes = row.get("upvotes", 0) or 0
        comments = row.get("num_comments", 0) or 0
        project_page = row.get("project_page", "")
        parts: list[str] = []
        if upvotes:
            parts.append(f"🔺 {_fmt_large_number(upvotes)} upvotes")
        if comments:
            parts.append(f"💬 {_fmt_large_number(comments)} comments")
        if project_page:
            parts.append(f"[Project ↗]({project_page})")
        if parts:
            st.caption("  ·  ".join(parts))

        keywords = row.get("ai_keywords", "")
        if keywords:
            st.caption(f"Keywords: {keywords}")

        if show_abstract:
            abstract = row.get("abstract", "")
            if abstract:
                with st.expander("Abstract"):
                    st.write(abstract)


def render_space_card(row: pd.Series) -> None:
    """Render a single HuggingFace Space as a card."""
    space_id = row.get("space_id", "")
    hf_url = row.get("hf_url", "")

    with st.container(border=True):
        if hf_url:
            st.markdown(f"**[{space_id}]({hf_url})**")
        else:
            st.markdown(f"**{space_id}**")

        # Inline stat line — never truncates
        parts: list[str] = []
        likes = row.get("likes", 0)
        if likes:
            parts.append(f"❤️ {_fmt_large_number(likes)} likes")
        sdk = row.get("sdk", "") or "Unknown"
        parts.append(f"SDK: {sdk}")
        author = row.get("author", "")
        if author:
            parts.append(f"by {author}")
        updated = _fmt_date(row.get("last_modified"))
        if updated:
            parts.append(f"Updated: {updated}")
        if parts:
            st.caption("  ·  ".join(parts))

        tags = row.get("tags", "")
        if tags:
            st.caption(f"Tags: {tags}")


def render_model_card(row: pd.Series) -> None:
    """Render a single HuggingFace model as a Streamlit card."""
    model_id = row.get("model_id", "")
    hf_url = row.get("hf_url", "")

    with st.container(border=True):
        if hf_url:
            st.markdown(f"**[{model_id}]({hf_url})**")
        else:
            st.markdown(f"**{model_id}**")

        # Inline stat line — never truncates
        parts: list[str] = []
        likes = row.get("likes", 0)
        downloads = row.get("downloads", 0)
        if likes:
            parts.append(f"❤️ {_fmt_large_number(likes)} likes")
        if downloads:
            parts.append(f"⬇️ {_fmt_large_number(downloads)} downloads")
        task = row.get("pipeline_tag", "")
        if task:
            parts.append(f"Task: {task}")
        updated = _fmt_date(row.get("last_modified"))
        if updated:
            parts.append(f"Updated: {updated}")
        if parts:
            st.caption("  ·  ".join(parts))

        tags = row.get("tags", "")
        if tags:
            st.caption(f"Tags: {tags}")


def render_github_card(row: pd.Series) -> None:
    """Render a single GitHub repository as a Streamlit card."""
    full_name = row.get("full_name", row.get("name", ""))
    html_url = row.get("html_url", "")

    with st.container(border=True):
        if html_url:
            st.markdown(f"**[{full_name}]({html_url})**")
        else:
            st.markdown(f"**{full_name}**")

        desc = row.get("description", "")
        if desc:
            st.caption(desc)

        # Inline stat line — never truncates
        parts: list[str] = []
        stars = row.get("stars", 0)
        forks = row.get("forks", 0)
        if stars:
            parts.append(f"⭐ {_fmt_large_number(stars)}")
        if forks:
            parts.append(f"🍴 {_fmt_large_number(forks)}")
        lang = row.get("language", "")
        if lang:
            parts.append(lang)
        pushed = _fmt_date(row.get("pushed_at"))
        if pushed:
            parts.append(f"Pushed: {pushed}")
        if parts:
            st.caption("  ·  ".join(parts))

        topics = row.get("topics", "")
        if topics:
            st.caption(f"Topics: {topics}")


def _fmt_date(value) -> str:
    """Format a date string or datetime to 'YYYY-MM-DD'."""
    if value is None or value == "":
        return ""
    try:
        if hasattr(value, "strftime"):
            return value.strftime("%Y-%m-%d")
        s = str(value)
        return s[:10] if len(s) >= 10 else s
    except Exception:
        return str(value)


def _fmt_large_number(n) -> str:
    """Format 13922 → '13.9K', 1200000 → '1.2M'."""
    try:
        n = int(n)
        if n >= 1_000_000:
            return f"{n / 1_000_000:.1f}M"
        if n >= 1_000:
            return f"{n / 1_000:.1f}K"
        return str(n)
    except Exception:
        return str(n)
