import os
from dotenv import load_dotenv

load_dotenv()

# ---- arXiv ------------------------------------------------------------------
ARXIV_BASE_URL = "https://export.arxiv.org/api/query"
ARXIV_CATEGORIES = {
    "cs.AI":   "Artificial Intelligence",
    "cs.LG":   "Machine Learning",
    "cs.CV":   "Computer Vision",
    "cs.CL":   "Computation & Language (NLP)",
    "cs.NE":   "Neural & Evolutionary Computing",
    "stat.ML": "Statistics - Machine Learning",
}
ARXIV_ATOM_NS = "http://www.w3.org/2005/Atom"

# ---- Papers With Code -------------------------------------------------------
PWC_BASE_URL = "https://paperswithcode.com/api/v1"

# ---- Hugging Face -----------------------------------------------------------
HF_DEFAULT_LIMIT = 20

# ---- GitHub -----------------------------------------------------------------
GITHUB_API_BASE = "https://api.github.com"
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")

# ---- Streamlit Cache --------------------------------------------------------
CACHE_TTL_SECONDS = 300  # 5 minutes; busted by the Refresh All button
