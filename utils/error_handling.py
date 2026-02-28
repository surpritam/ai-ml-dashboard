from __future__ import annotations

from typing import Optional

import pandas as pd


def safe_fetch(
    fetcher_fn,
    *args,
    source_name: str = "API",
    **kwargs,
) -> tuple[Optional[pd.DataFrame], Optional[str]]:
    """
    Call fetcher_fn(*args, **kwargs).
    Returns (dataframe, None) on success or (None, error_message) on failure.
    """
    try:
        return fetcher_fn(*args, **kwargs), None
    except RuntimeError as e:
        return None, str(e)
    except Exception as e:
        return None, f"Unexpected error from {source_name}: {e}"
