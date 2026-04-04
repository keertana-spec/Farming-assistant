"""
services/schemes_config.py
--------------------------
Configuration file for the Government Schemes Service.

As a beginner, think of this file like a settings panel.
If something changes (e.g. the dataset file name, or Ollama's address),
you only need to update it HERE — not inside every function.
"""

import os

# ---------------------------------------------------------------------------
# 📂 Dataset Paths
# ---------------------------------------------------------------------------

# Root of the whole project (one level above this file's folder)
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# Folder where all data files should be placed
DATA_DIR = os.path.join(PROJECT_ROOT, "data")

# Primary dataset: place your Kaggle CSV here.
# Download from: https://www.kaggle.com/datasets/avi1256/indian-government-schemes
# File name after download is usually: Indian_government_schemes.csv
#   → Put it at:  <project_root>/data/Indian_government_schemes.csv
KAGGLE_CSV_FILENAME = "Indian_government_schemes.csv"
KAGGLE_CSV_PATH     = os.path.join(DATA_DIR, KAGGLE_CSV_FILENAME)

# Fallback JSON (the small hand-crafted file already in data/)
FALLBACK_JSON_PATH = os.path.join(DATA_DIR, "schemes.json")

# Kaggle dataset identifier (used when auto-downloading via kagglehub)
KAGGLE_DATASET_ID = "avi1256/indian-government-schemes"

# ---------------------------------------------------------------------------
# 🗂️ Column Name Aliases
# ---------------------------------------------------------------------------
# The Kaggle dataset may use different column names depending on the version.
# We list every likely alias for each logical field.
# The normalizer will try each alias in order until it finds a match.

COLUMN_ALIASES = {
    "scheme_name": [
        "scheme_name", "scheme name", "schemename", "name",
        "scheme", "yojana_name", "scheme_title", "title",
    ],
    "category": [
        "category", "sector", "type", "scheme_type", "scheme_category",
        "department", "ministry", "ministry_department",
    ],
    "eligibility": [
        "eligibility", "eligibility_criteria", "who_can_apply",
        "eligible_beneficiaries", "beneficiary", "beneficiaries",
        "target_beneficiary",
    ],
    "benefits": [
        "benefits", "benefit", "grant", "assistance", "financial_assistance",
        "scheme_benefits", "what_you_get", "subsidy",
    ],
    "state": [
        "state", "states", "applicable_state", "state_name", "region",
        "coverage", "geographical_coverage", "applicable_region",
    ],
    "description": [
        "description", "details", "scheme_details", "scheme_description",
        "overview", "about", "about_scheme", "summary", "brief",
    ],
    "target_group": [
        "target_group", "target group", "target_beneficiary", "target_audience",
        "intended_for", "who_is_it_for", "farmers_type",
    ],
    "application_process": [
        "application_process", "how_to_apply", "application", "apply",
        "registration_process", "application_link", "apply_link", "portal",
    ],
}

# ---------------------------------------------------------------------------
# 🤖 Ollama Settings
# ---------------------------------------------------------------------------

OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_MODEL    = "llama3"          # Change to "gemma", "mistral", etc. if needed
OLLAMA_TIMEOUT  = 30                # seconds to wait before giving up

# Prompt template sent to Ollama.
# {scheme_text} will be replaced with the scheme's details at runtime.
OLLAMA_PROMPT_TEMPLATE = """
You are a helpful assistant explaining Indian government farming schemes to rural farmers.
Explain the following scheme in very simple, easy-to-understand language.
Use short sentences. Focus on: what the scheme gives, who can get it, and how to apply.

Scheme details:
{scheme_text}

Reply in 3-5 sentences only.
"""

# ---------------------------------------------------------------------------
# 🔍 Fuzzy Search
# ---------------------------------------------------------------------------

# Minimum similarity score (0-100) for a fuzzy match to be accepted
FUZZY_SCORE_THRESHOLD = 55

# Maximum number of results to return from a search
MAX_SEARCH_RESULTS = 10
