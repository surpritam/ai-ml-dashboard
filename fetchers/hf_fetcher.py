from __future__ import annotations

from typing import Optional

import pandas as pd
from huggingface_hub import HfApi

from config import HF_DEFAULT_LIMIT


_hf_api = HfApi()  # module-level singleton; thread-safe for reads


def fetch_hf_models(
    limit: int = HF_DEFAULT_LIMIT,
    sort: str = "trendingScore",
    pipeline_tag: Optional[str] = None,
) -> pd.DataFrame:
    """
    Fetch trending models from Hugging Face Hub.

    Returns a DataFrame with columns:
        model_id, author, likes, downloads, pipeline_tag, tags, last_modified, hf_url
    """
    try:
        models = list(
            _hf_api.list_models(
                sort=sort,
                limit=limit,
                full=True,
                pipeline_tag=pipeline_tag,
            )
        )
        rows = []
        for m in models:
            model_id = m.modelId or m.id or ""
            rows.append({
                "model_id": model_id,
                "author": model_id.split("/")[0] if "/" in model_id else model_id,
                "likes": m.likes or 0,
                "downloads": getattr(m, "downloads", 0) or 0,
                "pipeline_tag": m.pipeline_tag or "Unknown",
                "tags": ", ".join((m.tags or [])[:5]),
                "last_modified": str(m.lastModified or "")[:10],
                "hf_url": f"https://huggingface.co/{model_id}",
            })
        return pd.DataFrame(rows)

    except Exception as e:
        raise RuntimeError(f"Hugging Face models fetch failed: {e}") from e


def fetch_hf_spaces(
    limit: int = HF_DEFAULT_LIMIT,
    sort: str = "trendingScore",
) -> pd.DataFrame:
    """
    Fetch trending Spaces from Hugging Face Hub.

    Returns a DataFrame with columns:
        space_id, author, likes, sdk, tags, last_modified, hf_url
    """
    try:
        spaces = list(
            _hf_api.list_spaces(
                sort=sort,
                limit=limit,
                full=True,
            )
        )
        rows = []
        for s in spaces:
            space_id = s.id or ""
            rows.append({
                "space_id": space_id,
                "author": space_id.split("/")[0] if "/" in space_id else space_id,
                "likes": s.likes or 0,
                "sdk": getattr(s, "sdk", None) or "Unknown",
                "tags": ", ".join((s.tags or [])[:5]),
                "last_modified": str(s.lastModified or "")[:10],
                "hf_url": f"https://huggingface.co/spaces/{space_id}",
            })
        return pd.DataFrame(rows)

    except Exception as e:
        raise RuntimeError(f"Hugging Face spaces fetch failed: {e}") from e
