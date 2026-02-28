from __future__ import annotations

from datetime import date, datetime, timedelta

import pandas as pd
import plotly.express as px
import streamlit as st

from config import ARXIV_CATEGORIES, CACHE_TTL_SECONDS
from fetchers.arxiv_fetcher import fetch_arxiv_papers
from fetchers.github_fetcher import fetch_github_repos
from fetchers.hf_fetcher import fetch_hf_models, fetch_hf_spaces
from fetchers.pwc_fetcher import fetch_pwc_papers
from utils.error_handling import safe_fetch
from utils.formatting import (
    render_daily_paper_card,
    render_github_card,
    render_model_card,
    render_paper_card,
    render_space_card,
)
from utils.insights import (
    category_distribution,
    task_distribution,
    top_keywords,
    trend_by_week,
)

# ── Page config (must be first Streamlit call) ─────────────────────────────
st.set_page_config(
    page_title="AI/ML Research Dashboard",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Page routing state (seed from URL param on first load) ───────────────────
_VALID_PAGES = {"insights", "arxiv", "pwc", "hf", "github"}
if "page" not in st.session_state:
    _url_page = st.query_params.get("page", "insights")
    st.session_state.page = _url_page if _url_page in _VALID_PAGES else "insights"


def _go(page: str) -> None:
    st.session_state.page = page
    st.query_params["page"] = page
    st.rerun()


# ── Cached fetcher wrappers ─────────────────────────────────────────────────

@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def cached_fetch_arxiv(categories_tuple: tuple, max_results: int, date_from: str) -> pd.DataFrame:
    return fetch_arxiv_papers(list(categories_tuple), max_results, date_from)


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def cached_fetch_arxiv_daterange(categories_tuple: tuple, date_from: str, date_to: str) -> pd.DataFrame:
    return fetch_arxiv_papers(list(categories_tuple), max_results=200, date_from=date_from, date_to=date_to)


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def cached_fetch_pwc(page_size: int) -> pd.DataFrame:
    return fetch_pwc_papers(page_size)


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def cached_fetch_hf_models(limit: int) -> pd.DataFrame:
    return fetch_hf_models(limit)


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def cached_fetch_hf_spaces(limit: int) -> pd.DataFrame:
    return fetch_hf_spaces(limit)


@st.cache_data(ttl=CACHE_TTL_SECONDS, show_spinner=False)
def cached_fetch_github(per_page: int, pushed_within_days: int) -> pd.DataFrame:
    return fetch_github_repos(per_page, pushed_within_days)


# ── Sidebar ─────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("Navigation")
    if st.button("📊 Overview", use_container_width=True,
                 type="primary" if st.session_state.page == "insights" else "secondary"):
        _go("insights")
    if st.button("📄 arXiv Papers", use_container_width=True,
                 type="primary" if st.session_state.page == "arxiv" else "secondary"):
        _go("arxiv")
    if st.button("📰 HF Daily Papers", use_container_width=True,
                 type="primary" if st.session_state.page == "pwc" else "secondary"):
        _go("pwc")
    if st.button("🤗 Hugging Face Hub", use_container_width=True,
                 type="primary" if st.session_state.page == "hf" else "secondary"):
        _go("hf")
    if st.button("🐙 GitHub Repos", use_container_width=True,
                 type="primary" if st.session_state.page == "github" else "secondary"):
        _go("github")

    st.divider()
    st.subheader("Filters")
    st.subheader("arXiv")
    selected_categories = st.multiselect(
        "Categories",
        options=list(ARXIV_CATEGORIES.keys()),
        default=["cs.AI", "cs.LG"],
        format_func=lambda k: f"{k} — {ARXIV_CATEGORIES[k]}",
    )
    paper_count = st.slider("Results per source", min_value=5, max_value=50, value=20, step=5)
    date_range_days = st.slider("Date range (days back)", min_value=1, max_value=90, value=14)
    date_from = (date.today() - timedelta(days=date_range_days)).strftime("%Y%m%d")

    st.divider()
    st.subheader("GitHub")
    gh_pushed_days = st.slider("Repos pushed within N days", min_value=7, max_value=365, value=30)

    st.divider()
    show_abstracts = st.checkbox("Show abstracts", value=False, key="show_abstracts")

    st.divider()
    st.caption("Data refreshes every 5 min or on demand.")


# ── Header ──────────────────────────────────────────────────────────────────
col_title, col_btn = st.columns([5, 1])
with col_title:
    st.title("AI/ML Research Dashboard")
    st.caption("Live trends from arXiv · HF Daily Papers · Hugging Face Hub · GitHub")
with col_btn:
    st.write("")
    if st.button("Refresh All", type="primary", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

if "last_refresh" not in st.session_state:
    st.session_state.last_refresh = datetime.now().strftime("%H:%M:%S")
st.caption(f"Last refreshed at {st.session_state.last_refresh}")

st.divider()

page = st.session_state.page
# Keep URL in sync with current page
st.query_params["page"] = page


# ── Page: Insights (Overview / Home) ────────────────────────────────────────
if page == "insights":
    st.subheader("AI/ML Research Overview")
    st.caption("A live snapshot across arXiv · HF Daily Papers · Hugging Face Hub · GitHub")

    if not selected_categories:
        st.warning("Select at least one arXiv category in the sidebar to generate insights.")
        st.stop()

    # ── Fetch all data ──────────────────────────────────────────────────────
    with st.spinner("Loading insight data…"):
        df_pwc_ins, _ = safe_fetch(cached_fetch_pwc, 50, source_name="HF Daily Papers")
        df_models_ins, _ = safe_fetch(cached_fetch_hf_models, 50, source_name="HF Models")
        df_gh_ins, _ = safe_fetch(cached_fetch_github, 20, gh_pushed_days, source_name="GitHub")

        _cats_tuple = tuple(sorted(selected_categories))
        _today = date.today()
        _dfs_weekly: list[pd.DataFrame] = []
        arxiv_wide_err: str | None = None
        for _w in range(4):
            _wk_end = _today - timedelta(days=_w * 7)
            _wk_start = _wk_end - timedelta(days=6)
            _df_w, _err_w = safe_fetch(
                cached_fetch_arxiv_daterange,
                _cats_tuple,
                _wk_start.strftime("%Y%m%d"),
                _wk_end.strftime("%Y%m%d"),
                source_name="arXiv (trend)",
            )
            if _df_w is not None and not _df_w.empty:
                _dfs_weekly.append(_df_w)
            if _err_w and arxiv_wide_err is None:
                arxiv_wide_err = _err_w
        if _dfs_weekly:
            df_arxiv_wide = pd.concat(_dfs_weekly, ignore_index=True)
            if "arxiv_id" in df_arxiv_wide.columns:
                df_arxiv_wide = df_arxiv_wide.drop_duplicates(subset=["arxiv_id"]).reset_index(drop=True)
        else:
            df_arxiv_wide = None

    # ── Summary metrics ─────────────────────────────────────────────────────
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("📄 arXiv (28 days)", len(df_arxiv_wide) if df_arxiv_wide is not None else 0)
    m2.metric("📰 HF Daily Papers", len(df_pwc_ins) if df_pwc_ins is not None else 0)
    m3.metric("🤗 HF Models", len(df_models_ins) if df_models_ins is not None else 0)
    m4.metric("🐙 GitHub Repos", len(df_gh_ins) if df_gh_ins is not None else 0)

    st.divider()

    # ── Explore by Source buttons ────────────────────────────────────────────
    st.markdown("#### Explore by Source")
    nav1, nav2, nav3, nav4 = st.columns(4)
    with nav1:
        if st.button("📄 arXiv Papers", use_container_width=True, key="home_arxiv"):
            _go("arxiv")
    with nav2:
        if st.button("📰 HF Daily Papers", use_container_width=True, key="home_pwc"):
            _go("pwc")
    with nav3:
        if st.button("🤗 Hugging Face Hub", use_container_width=True, key="home_hf"):
            _go("hf")
    with nav4:
        if st.button("🐙 GitHub Repos", use_container_width=True, key="home_github"):
            _go("github")

    st.divider()

    # ── Today's Top Picks ────────────────────────────────────────────────────
    st.markdown("### 🔥 Today's Top Picks")
    pick1, pick2, pick3 = st.columns(3)

    with pick1:
        st.markdown("**📰 Hottest Paper Today**")
        st.caption("Highest upvotes on HF Daily Papers")
        if df_pwc_ins is not None and not df_pwc_ins.empty:
            render_daily_paper_card(
                df_pwc_ins.sort_values("upvotes", ascending=False).iloc[0],
                show_abstract=False,
            )
        else:
            st.info("HF Daily Papers unavailable.")

    with pick2:
        st.markdown("**🤗 Top Trending Model**")
        st.caption("Most trending on Hugging Face Hub")
        if df_models_ins is not None and not df_models_ins.empty:
            render_model_card(df_models_ins.iloc[0])
        else:
            st.info("HF model data unavailable.")

    with pick3:
        st.markdown("**🐙 Top GitHub Repo**")
        st.caption("Most starred AI/ML repo (active recently)")
        if df_gh_ins is not None and not df_gh_ins.empty:
            render_github_card(
                df_gh_ins.sort_values("stars", ascending=False).iloc[0]
            )
        else:
            st.info("GitHub data unavailable.")

    st.divider()

    # ── Research Trend ───────────────────────────────────────────────────────
    st.markdown("### 📈 Research Trend — Last 28 Days")
    st.caption(f"Papers published per week · Categories: {', '.join(selected_categories)}")

    if arxiv_wide_err:
        st.error(f"Could not load trend data: {arxiv_wide_err}")
    elif df_arxiv_wide is None or df_arxiv_wide.empty:
        st.info("Not enough data for trend chart.")
    else:
        df_trend = trend_by_week(df_arxiv_wide)
        if df_trend.empty:
            st.info("Not enough dated papers to draw a trend chart.")
        else:
            week_order = sorted(df_trend["week_label"].unique())
            fig_trend = px.line(
                df_trend,
                x="week_label",
                y="count",
                color="category",
                markers=True,
                labels={"week_label": "Week of", "count": "Papers published", "category": "Category"},
                color_discrete_sequence=px.colors.qualitative.Set2,
                category_orders={"week_label": week_order},
            )
            fig_trend.update_layout(
                margin=dict(l=0, r=0, t=10, b=0),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                xaxis_title=None,
                plot_bgcolor="rgba(0,0,0,0)",
                paper_bgcolor="rgba(0,0,0,0)",
            )
            fig_trend.update_xaxes(showgrid=False)
            fig_trend.update_yaxes(gridcolor="rgba(128,128,128,0.15)")
            st.plotly_chart(fig_trend, use_container_width=True)

    st.divider()

    # ── Keywords + Distribution side by side ─────────────────────────────────
    col_left, col_right = st.columns(2)

    with col_left:
        st.markdown("### 🏷️ Trending Keywords")
        st.caption("Most frequent meaningful terms in arXiv paper titles (last 28 days).")
        if df_arxiv_wide is not None and not df_arxiv_wide.empty:
            df_kw = top_keywords(df_arxiv_wide, n=20)
            if not df_kw.empty:
                fig_kw = px.bar(
                    df_kw, x="count", y="word", orientation="h",
                    labels={"count": "Occurrences", "word": ""},
                    color="count", color_continuous_scale="Blues",
                )
                fig_kw.update_layout(
                    height=520, margin=dict(l=0, r=0, t=10, b=0),
                    coloraxis_showscale=False,
                    plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                )
                fig_kw.update_xaxes(showgrid=False)
                fig_kw.update_yaxes(gridcolor="rgba(128,128,128,0.15)")
                st.plotly_chart(fig_kw, use_container_width=True)
            else:
                st.info("Not enough title data for keyword chart.")
        else:
            st.info("arXiv data not available.")

    with col_right:
        st.markdown("### 🎯 Where Research Meets Practice")
        st.caption("arXiv paper categories vs. Hugging Face trending model tasks.")
        tab_cats, tab_tasks = st.tabs(["arXiv by Category", "HF Models by Task"])

        with tab_cats:
            if df_arxiv_wide is not None and not df_arxiv_wide.empty:
                df_cats = category_distribution(df_arxiv_wide, n=10)
                if not df_cats.empty:
                    fig_cats = px.bar(
                        df_cats, x="count", y="category", orientation="h",
                        labels={"count": "Papers", "category": ""},
                        color="count", color_continuous_scale="Teal",
                    )
                    fig_cats.update_layout(
                        height=400, margin=dict(l=0, r=0, t=10, b=0),
                        coloraxis_showscale=False,
                        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                    )
                    fig_cats.update_xaxes(showgrid=False)
                    fig_cats.update_yaxes(gridcolor="rgba(128,128,128,0.15)")
                    st.plotly_chart(fig_cats, use_container_width=True)
            else:
                st.info("arXiv data not available.")

        with tab_tasks:
            if df_models_ins is not None and not df_models_ins.empty:
                df_tasks = task_distribution(df_models_ins, n=12)
                if not df_tasks.empty:
                    fig_tasks = px.bar(
                        df_tasks, x="count", y="task", orientation="h",
                        labels={"count": "Trending models", "task": ""},
                        color="count", color_continuous_scale="Oranges",
                    )
                    fig_tasks.update_layout(
                        height=400, margin=dict(l=0, r=0, t=10, b=0),
                        coloraxis_showscale=False,
                        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
                    )
                    fig_tasks.update_xaxes(showgrid=False)
                    fig_tasks.update_yaxes(gridcolor="rgba(128,128,128,0.15)")
                    st.plotly_chart(fig_tasks, use_container_width=True)
            else:
                st.info("Hugging Face model data not available.")


# ── Page: arXiv Papers ───────────────────────────────────────────────────────
elif page == "arxiv":
    if st.button("← Back to Overview"):
        _go("insights")
    st.subheader("Latest arXiv Papers")

    if not selected_categories:
        st.warning("Select at least one arXiv category in the sidebar.")
    else:
        with st.spinner("Fetching arXiv papers…"):
            df_arxiv, err = safe_fetch(
                cached_fetch_arxiv,
                tuple(sorted(selected_categories)),
                paper_count,
                date_from,
                source_name="arXiv",
            )
        if err:
            st.error(f"Could not load arXiv papers: {err}")
        elif df_arxiv is None or df_arxiv.empty:
            st.info("No papers found for the selected filters. Try a wider date range or more categories.")
        else:
            st.caption(
                f"Showing {len(df_arxiv)} papers · Categories: {', '.join(selected_categories)} · "
                f"Last {date_range_days} days"
            )
            for _, row in df_arxiv.iterrows():
                render_paper_card(row, show_abstract=show_abstracts)


# ── Page: HF Daily Papers ────────────────────────────────────────────────────
elif page == "pwc":
    if st.button("← Back to Overview"):
        _go("insights")
    st.subheader("Today's AI Papers on Hugging Face")
    st.caption("Sourced from huggingface.co/papers — the successor to Papers With Code")

    with st.spinner("Fetching daily papers…"):
        df_pwc, err = safe_fetch(cached_fetch_pwc, paper_count, source_name="HF Daily Papers")
    if err:
        st.error(f"Could not load HF Daily Papers: {err}")
    elif df_pwc is None or df_pwc.empty:
        st.info("No papers found.")
    else:
        st.caption(f"Showing {len(df_pwc)} papers")
        for _, row in df_pwc.iterrows():
            render_daily_paper_card(row, show_abstract=show_abstracts)


# ── Page: Hugging Face Hub ───────────────────────────────────────────────────
elif page == "hf":
    if st.button("← Back to Overview"):
        _go("insights")
    st.subheader("Hugging Face Hub")
    hf_tab_models, hf_tab_spaces = st.tabs(["Trending Models", "Trending Spaces"])

    with hf_tab_models:
        with st.spinner("Fetching trending models…"):
            df_models, err = safe_fetch(cached_fetch_hf_models, paper_count, source_name="HF Models")
        if err:
            st.error(f"Could not load Hugging Face models: {err}")
        elif df_models is None or df_models.empty:
            st.info("No models found.")
        else:
            st.caption(f"Showing {len(df_models)} trending models")
            for _, row in df_models.iterrows():
                render_model_card(row)

    with hf_tab_spaces:
        with st.spinner("Fetching trending spaces…"):
            df_spaces, err = safe_fetch(cached_fetch_hf_spaces, paper_count, source_name="HF Spaces")
        if err:
            st.error(f"Could not load Hugging Face spaces: {err}")
        elif df_spaces is None or df_spaces.empty:
            st.info("No spaces found.")
        else:
            st.caption(f"Showing {len(df_spaces)} trending spaces")
            for _, row in df_spaces.iterrows():
                render_space_card(row)


# ── Page: GitHub Repos ───────────────────────────────────────────────────────
elif page == "github":
    if st.button("← Back to Overview"):
        _go("insights")
    st.subheader("Trending AI/ML GitHub Repositories")

    with st.spinner("Fetching GitHub repos…"):
        df_gh, err = safe_fetch(
            cached_fetch_github, paper_count, gh_pushed_days, source_name="GitHub"
        )
    if err:
        st.error(f"Could not load GitHub repos: {err}")
    elif df_gh is None or df_gh.empty:
        st.info("No repositories found.")
    else:
        st.caption(f"Showing {len(df_gh)} repos · Pushed within the last {gh_pushed_days} days")
        for _, row in df_gh.iterrows():
            render_github_card(row)
