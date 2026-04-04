"""
services/scheme_service.py
--------------------------
Government Schemes Backend Module — AI Farmer Assistant
========================================================

What this file does (plain English):
  1. Loads a CSV/JSON dataset of Indian government farming schemes.
  2. Cleans and standardises the column names so we don't depend on exact headers.
  3. Lets you search schemes by keyword, state, or category.
  4. Recommends schemes that match a specific farmer's profile.
  5. Uses Ollama (a local LLM server) to explain any scheme in simple language.
     If Ollama is not running, a safe plain-text summary is returned instead.

All functions return plain Python dicts/lists so they can be served directly
by FastAPI routes in the future.

─────────────────────────────────────────────────────────────────────────────
HOW TO USE (quick start):
─────────────────────────────────────────────────────────────────────────────
  1. Place your Kaggle CSV at:
       <project_root>/data/Indian_government_schemes.csv
     Download it from:
       https://www.kaggle.com/datasets/avi1256/indian-government-schemes

  2. Install dependencies:
       pip install -r requirements.txt

  3. Run this file directly to see example outputs:
       python services/scheme_service.py
─────────────────────────────────────────────────────────────────────────────
"""

# ─── Standard library ────────────────────────────────────────────────────────
import json
import logging
import os
import re

# ─── Third-party ─────────────────────────────────────────────────────────────
import pandas as pd

# Fuzzy string matching — try rapidfuzz first (faster), fall back to difflib
try:
    from rapidfuzz import fuzz, process as fuzz_process
    _FUZZY_ENGINE = "rapidfuzz"
except ImportError:
    import difflib
    _FUZZY_ENGINE = "difflib"

# HTTP requests for Ollama
try:
    import requests as _requests
    _REQUESTS_AVAILABLE = True
except ImportError:
    _REQUESTS_AVAILABLE = False

# ─── Project config ───────────────────────────────────────────────────────────
from services.schemes_config import (
    KAGGLE_CSV_PATH,
    FALLBACK_JSON_PATH,
    KAGGLE_DATASET_ID,
    COLUMN_ALIASES,
    OLLAMA_BASE_URL,
    OLLAMA_MODEL,
    OLLAMA_TIMEOUT,
    OLLAMA_PROMPT_TEMPLATE,
    FUZZY_SCORE_THRESHOLD,
    MAX_SEARCH_RESULTS,
)

# ─── Logging setup ────────────────────────────────────────────────────────────
logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(name)s | %(message)s")
logger = logging.getLogger("scheme_service")

# ─── Module-level cache ───────────────────────────────────────────────────────
# We load the dataset once and keep it in memory.
# This avoids re-reading the file on every function call.
_SCHEMES_DF: pd.DataFrame | None = None


# =============================================================================
# 1. DATASET LOADING
# =============================================================================

def load_scheme_dataset(path: str = None) -> pd.DataFrame:
    """
    Load the government schemes dataset into a pandas DataFrame.

    Priority order:
      1. 'path' argument (if provided by the caller)
      2. Kaggle CSV at  data/Indian_government_schemes.csv
      3. Kaggle auto-download via kagglehub (requires Kaggle credentials)
      4. Fallback to the bundled data/schemes.json

    Parameters
    ----------
    path : str, optional
        Absolute or relative path to a CSV or JSON file.

    Returns
    -------
    pd.DataFrame
        A DataFrame with at least some scheme data, never raises on failure.
    """
    global _SCHEMES_DF

    # ── Try caller-supplied path ──────────────────────────────────────────────
    if path:
        df = _load_from_path(path)
        if df is not None:
            _SCHEMES_DF = normalize_columns(clean_scheme_data(df))
            logger.info("Loaded %d schemes from: %s", len(_SCHEMES_DF), path)
            return _SCHEMES_DF

    # ── Try the default Kaggle CSV ────────────────────────────────────────────
    if os.path.exists(KAGGLE_CSV_PATH):
        df = _load_from_path(KAGGLE_CSV_PATH)
        if df is not None:
            _SCHEMES_DF = normalize_columns(clean_scheme_data(df))
            logger.info("Loaded %d schemes from Kaggle CSV.", len(_SCHEMES_DF))
            return _SCHEMES_DF

    # ── Try auto-download via kagglehub ───────────────────────────────────────
    df = _try_kagglehub_download()
    if df is not None:
        _SCHEMES_DF = normalize_columns(clean_scheme_data(df))
        logger.info("Loaded %d schemes via kagglehub.", len(_SCHEMES_DF))
        return _SCHEMES_DF

    # ── Last resort: bundled JSON ─────────────────────────────────────────────
    logger.warning("Using fallback JSON. Add the Kaggle CSV for full functionality.")
    _SCHEMES_DF = _load_fallback_json()
    return _SCHEMES_DF


def _load_from_path(path: str) -> pd.DataFrame | None:
    """Read a CSV or JSON file and return a DataFrame, or None on failure."""
    try:
        ext = os.path.splitext(path)[-1].lower()
        if ext == ".csv":
            df = pd.read_csv(path, encoding="utf-8", on_bad_lines="skip")
        elif ext == ".json":
            df = pd.read_json(path)
        else:
            # Try CSV first, then JSON
            try:
                df = pd.read_csv(path, encoding="utf-8", on_bad_lines="skip")
            except Exception:
                df = pd.read_json(path)
        return df if not df.empty else None
    except Exception as exc:
        logger.error("Could not read file %s: %s", path, exc)
        return None


def _try_kagglehub_download() -> pd.DataFrame | None:
    """
    Attempt to download the dataset using kagglehub.
    Requires  ~/.kaggle/kaggle.json  credentials to be present.
    Returns None silently if kagglehub is not installed or download fails.
    """
    try:
        import kagglehub  # noqa — optional dependency
        logger.info("Attempting kagglehub download of '%s' …", KAGGLE_DATASET_ID)
        local_dir = kagglehub.dataset_download(KAGGLE_DATASET_ID)
        # Find the first CSV inside the downloaded folder
        for fname in os.listdir(local_dir):
            if fname.endswith(".csv"):
                csv_path = os.path.join(local_dir, fname)
                df = _load_from_path(csv_path)
                if df is not None:
                    logger.info("kagglehub download succeeded: %s", csv_path)
                    return df
    except Exception as exc:
        logger.info("kagglehub download skipped: %s", exc)
    return None


def _load_fallback_json() -> pd.DataFrame:
    """
    Load the small bundled schemes.json as a DataFrame.
    This is the absolute last resort — returns an empty DataFrame if even
    the JSON is missing.
    """
    try:
        with open(FALLBACK_JSON_PATH, encoding="utf-8") as f:
            data = json.load(f)
        # The JSON is a dict like {"pm_kisan": "description …"}
        # Convert it to a legible DataFrame
        rows = [{"scheme_name": k, "description": v} for k, v in data.items()]
        df = pd.DataFrame(rows)
        return df
    except Exception as exc:
        logger.error("Fallback JSON also failed: %s", exc)
        return pd.DataFrame()


# =============================================================================
# 2. COLUMN NORMALISATION
# =============================================================================

def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """
    Map whatever column names exist in the DataFrame to our standard names.

    For example, a dataset might have 'Scheme Name', 'SCHEME_NAME', or
    'schemename' — all of these get renamed to 'scheme_name'.

    Columns that don't match any alias are kept as-is (they might still be
    useful for display).

    Parameters
    ----------
    df : pd.DataFrame
        Raw DataFrame from the dataset file.

    Returns
    -------
    pd.DataFrame
        DataFrame with standardised column names.
    """
    if df.empty:
        return df

    # Build a lookup: lowercase-stripped alias → standard name
    alias_map: dict[str, str] = {}
    for standard_name, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            alias_map[alias.lower().strip()] = standard_name

    # Build rename dictionary
    rename: dict[str, str] = {}
    for col in df.columns:
        key = re.sub(r"[\s_]+", "_", col.lower().strip())   # normalise spaces/underscores
        if key in alias_map:
            rename[col] = alias_map[key]
        elif col.lower().strip() in alias_map:
            rename[col] = alias_map[col.lower().strip()]

    if rename:
        df = df.rename(columns=rename)
        logger.debug("Renamed columns: %s", rename)

    return df


# =============================================================================
# 3. DATA CLEANING
# =============================================================================

def clean_scheme_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    Clean a raw schemes DataFrame:
      - Remove completely empty rows
      - Strip leading/trailing whitespace from string columns
      - Replace truly empty strings with NaN (so .fillna works later)
      - Deduplicate rows

    Parameters
    ----------
    df : pd.DataFrame

    Returns
    -------
    pd.DataFrame
        A cleaner DataFrame.
    """
    if df.empty:
        return df

    # Drop rows where ALL values are missing
    df = df.dropna(how="all")

    # Strip whitespace from every string column
    str_cols = df.select_dtypes(include="object").columns
    df[str_cols] = df[str_cols].apply(lambda col: col.str.strip())

    # Turn empty strings into NaN so we can treat them uniformly
    df.replace("", float("nan"), inplace=True)

    # Drop exact duplicate rows
    df = df.drop_duplicates()

    # Reset the index so row positions stay meaningful
    df = df.reset_index(drop=True)

    logger.debug("Cleaned DataFrame: %d rows, %d columns", len(df), len(df.columns))
    return df


# =============================================================================
# 4. INTERNAL HELPERS
# =============================================================================

def _get_df() -> pd.DataFrame:
    """Return the cached DataFrame, loading it first if needed."""
    global _SCHEMES_DF
    if _SCHEMES_DF is None:
        load_scheme_dataset()
    return _SCHEMES_DF


def _cell(row: pd.Series, col: str, default: str = "") -> str:
    """
    Safely retrieve a string value from a Series row.
    Returns `default` if the column doesn't exist or the value is NaN.
    """
    if col in row.index and pd.notna(row[col]):
        return str(row[col]).strip()
    return default


def _row_to_dict(row: pd.Series) -> dict:
    """Convert a DataFrame row to a clean JSON-serialisable dictionary."""
    return {
        k: (str(v).strip() if pd.notna(v) else "")
        for k, v in row.items()
    }


def _fuzzy_score(query: str, text: str) -> int:
    """
    Return a similarity score (0–100) between query and text.
    Uses rapidfuzz if available, otherwise difflib.
    """
    if not query or not text:
        return 0
    q, t = query.lower(), text.lower()
    if _FUZZY_ENGINE == "rapidfuzz":
        return int(fuzz.partial_ratio(q, t))
    else:
        # difflib returns a float 0.0–1.0; multiply × 100
        ratio = difflib.SequenceMatcher(None, q, t).ratio()
        return int(ratio * 100)


def _build_searchable_text(row: pd.Series) -> str:
    """
    Combine several fields into one text string for fuzzy searching.
    This lets a single query match scheme_name, description, category, etc.
    """
    parts = [
        _cell(row, "scheme_name"),
        _cell(row, "description"),
        _cell(row, "benefits"),
        _cell(row, "category"),
        _cell(row, "eligibility"),
        _cell(row, "target_group"),
    ]
    return " ".join(filter(None, parts))


# =============================================================================
# 5. SEARCH FUNCTIONS
# =============================================================================

def search_schemes(
    query: str,
    state: str = None,
    category: str = None,
) -> list[dict]:
    """
    Fuzzy-search schemes by a free-text query, with optional state/category filters.

    Parameters
    ----------
    query    : Free-text search string (e.g. "crop insurance subsidy")
    state    : Optional state filter  (e.g. "Tamil Nadu", "Maharashtra")
    category : Optional category filter (e.g. "agriculture", "insurance")

    Returns
    -------
    list of dicts — up to MAX_SEARCH_RESULTS matches, sorted by relevance.

    Example
    -------
    >>> results = search_schemes("paddy irrigation", state="Tamil Nadu")
    >>> print(results[0]["scheme_name"])
    """
    df = _get_df()
    if df.empty:
        return []

    working = df.copy()

    # ── Apply state filter first (fast string match) ──────────────────────────
    if state:
        state_col = "state" if "state" in working.columns else None
        if state_col:
            mask = working[state_col].str.contains(state, case=False, na=False)
            # Also include nation-wide schemes
            mask |= working[state_col].str.contains("all|national|india", case=False, na=False)
            working = working[mask]

    # ── Apply category filter ─────────────────────────────────────────────────
    if category and "category" in working.columns:
        cat_mask = working["category"].str.contains(category, case=False, na=False)
        working = working[cat_mask]

    if working.empty:
        return []

    # ── Score each remaining row with fuzzy matching ───────────────────────────
    scores = []
    for idx, row in working.iterrows():
        searchable = _build_searchable_text(row)
        score = _fuzzy_score(query, searchable)
        if score >= FUZZY_SCORE_THRESHOLD:
            scores.append((score, idx))

    # Sort by score descending and take the top N
    scores.sort(key=lambda x: x[0], reverse=True)
    top_indices = [idx for _, idx in scores[:MAX_SEARCH_RESULTS]]

    return [_row_to_dict(working.loc[i]) for i in top_indices]


# =============================================================================
# 6. FILTER BY STATE / CATEGORY
# =============================================================================

def get_schemes_by_state(state: str) -> list[dict]:
    """
    Return all schemes applicable to a given state (or national schemes).

    Parameters
    ----------
    state : e.g. "Tamil Nadu", "Rajasthan", "All"

    Returns
    -------
    list of dicts

    Example
    -------
    >>> schemes = get_schemes_by_state("Tamil Nadu")
    >>> len(schemes)
    12
    """
    df = _get_df()
    if df.empty or "state" not in df.columns:
        return _all_as_list(df)

    mask = (
        df["state"].str.contains(state, case=False, na=False) |
        df["state"].str.contains("all|national|india", case=False, na=False)
    )
    return [_row_to_dict(row) for _, row in df[mask].iterrows()]


def get_schemes_by_category(category: str) -> list[dict]:
    """
    Return all schemes belonging to a given category.

    Parameters
    ----------
    category : e.g. "insurance", "subsidy", "credit"

    Returns
    -------
    list of dicts

    Example
    -------
    >>> schemes = get_schemes_by_category("insurance")
    >>> len(schemes)
    5
    """
    df = _get_df()
    if df.empty or "category" not in df.columns:
        return _all_as_list(df)

    mask = df["category"].str.contains(category, case=False, na=False)
    return [_row_to_dict(row) for _, row in df[mask].iterrows()]


def _all_as_list(df: pd.DataFrame) -> list[dict]:
    """Return every row as a list of dicts — used when we can't filter."""
    return [_row_to_dict(row) for _, row in df.iterrows()]


# =============================================================================
# 7. SCHEME DETAILS
# =============================================================================

def get_scheme_details(scheme_name: str) -> dict:
    """
    Return full details of a single scheme by name (fuzzy match).

    Parameters
    ----------
    scheme_name : The scheme's name or a close approximation.

    Returns
    -------
    dict with all available fields, or {"error": "not found"} if nothing matches.

    Example
    -------
    >>> details = get_scheme_details("PM Kisan")
    >>> print(details["benefits"])
    """
    df = _get_df()
    if df.empty:
        return {"error": "Dataset not loaded."}

    if "scheme_name" not in df.columns:
        # Try to search in description if scheme_name column is absent
        results = search_schemes(scheme_name)
        return results[0] if results else {"error": f"Scheme '{scheme_name}' not found."}

    # Score every scheme name
    scores = []
    for idx, row in df.iterrows():
        name = _cell(row, "scheme_name")
        score = _fuzzy_score(scheme_name, name)
        scores.append((score, idx))

    best_score, best_idx = max(scores, key=lambda x: x[0])

    if best_score < FUZZY_SCORE_THRESHOLD:
        return {"error": f"No scheme closely matching '{scheme_name}' was found."}

    return _row_to_dict(df.loc[best_idx])


# =============================================================================
# 8. FARMER PROFILE RECOMMENDATION
# =============================================================================

def recommend_schemes_for_farmer(profile: dict) -> list[dict]:
    """
    Recommend government schemes that match a farmer's personal profile.

    The profile dictionary can contain any of the following keys
    (all are optional — the more you provide, the better the recommendations):

        state          : str   — e.g. "Tamil Nadu"
        crop           : str   — e.g. "paddy", "wheat", "cotton"
        land_size_acres: float — e.g. 2.5
        irrigation     : str   — "irrigated" or "rainfed"
        income_category: str   — "low", "medium", "high" (or annual income as str)
        farmer_type    : str   — "small", "marginal", "women", "SC", "ST"

    Parameters
    ----------
    profile : dict — see keys above

    Returns
    -------
    list of dicts — matched schemes sorted by relevance score (best first)

    Example
    -------
    >>> profile = {
    ...     "state": "Tamil Nadu",
    ...     "crop": "paddy",
    ...     "land_size_acres": 1.5,
    ...     "irrigation": "rainfed",
    ...     "income_category": "low",
    ...     "farmer_type": "small",
    ... }
    >>> recs = recommend_schemes_for_farmer(profile)
    >>> print(recs[0]["scheme_name"])
    """
    df = _get_df()
    if df.empty:
        return []

    # ─── Build a weighted query from the profile ──────────────────────────────
    query_parts = []

    crop = profile.get("crop", "")
    if crop:
        query_parts.append(crop)

    farmer_type = profile.get("farmer_type", "")
    if farmer_type:
        query_parts.append(farmer_type)

    income_cat = profile.get("income_category", "").lower()
    if income_cat in ("low", "bpl", "below poverty"):
        query_parts.extend(["small farmer", "marginal", "BPL", "subsidy"])
    elif income_cat == "medium":
        query_parts.extend(["farmer", "subsidy"])

    irrigation = profile.get("irrigation", "").lower()
    if irrigation in ("rainfed", "rain-fed", "non-irrigated"):
        query_parts.append("rainfed drought")
    elif irrigation in ("irrigated",):
        query_parts.append("irrigation water")

    land_size = profile.get("land_size_acres", None)
    if land_size is not None:
        if float(land_size) <= 2.5:
            query_parts.append("small marginal farmer")
        elif float(land_size) <= 5.0:
            query_parts.append("small farmer")

    query = " ".join(query_parts) if query_parts else "farmer scheme"

    # ─── Run search with state filter ────────────────────────────────────────
    state = profile.get("state", None)
    results = search_schemes(query, state=state)

    # ─── Boost scores for farmer_type mentions in eligibility/target_group ───
    boosted = []
    for item in results:
        boost = 0
        for field in ("eligibility", "target_group", "description", "benefits"):
            text = item.get(field, "").lower()
            if farmer_type and farmer_type.lower() in text:
                boost += 10
            if crop and crop.lower() in text:
                boost += 5
        item["_relevance_boost"] = boost
        boosted.append(item)

    boosted.sort(key=lambda x: x.get("_relevance_boost", 0), reverse=True)

    # Remove the internal boost field before returning
    for item in boosted:
        item.pop("_relevance_boost", None)

    return boosted[:MAX_SEARCH_RESULTS]


# =============================================================================
# 9. OLLAMA EXPLANATION
# =============================================================================

def explain_scheme_with_ollama(scheme_row: dict) -> dict:
    """
    Use the locally running Ollama LLM to explain a scheme in simple language.

    If Ollama is unreachable or any error occurs, a safe plain-text fallback
    summary is returned — the caller should never see an exception from here.

    Parameters
    ----------
    scheme_row : dict — one scheme record (e.g. from get_scheme_details())

    Returns
    -------
    dict with keys:
        "scheme_name"  : str
        "explanation"  : str — the LLM's simple explanation (or fallback)
        "source"       : "ollama" | "fallback"

    Example
    -------
    >>> scheme = get_scheme_details("PM Kisan")
    >>> result  = explain_scheme_with_ollama(scheme)
    >>> print(result["explanation"])
    """
    scheme_name = scheme_row.get("scheme_name", "Unknown Scheme")

    # Build a text block summarising the scheme for the LLM prompt
    relevant_fields = ["description", "benefits", "eligibility",
                       "application_process", "target_group", "category"]
    lines = [f"Scheme Name: {scheme_name}"]
    for field in relevant_fields:
        val = scheme_row.get(field, "")
        if val:
            lines.append(f"{field.replace('_', ' ').title()}: {val}")
    scheme_text = "\n".join(lines)

    # ── Try Ollama ────────────────────────────────────────────────────────────
    if _REQUESTS_AVAILABLE:
        try:
            prompt = OLLAMA_PROMPT_TEMPLATE.format(scheme_text=scheme_text)
            response = _requests.post(
                f"{OLLAMA_BASE_URL}/api/generate",
                json={"model": OLLAMA_MODEL, "prompt": prompt, "stream": False},
                timeout=OLLAMA_TIMEOUT,
            )
            response.raise_for_status()
            data = response.json()
            explanation = data.get("response", "").strip()
            if explanation:
                return {
                    "scheme_name": scheme_name,
                    "explanation": explanation,
                    "source": "ollama",
                }
        except Exception as exc:
            logger.info("Ollama unavailable (%s). Using fallback summary.", exc)

    # ── Fallback: build a readable summary without LLM ───────────────────────
    fallback = _build_fallback_summary(scheme_name, scheme_row)
    return {
        "scheme_name": scheme_name,
        "explanation": fallback,
        "source": "fallback",
    }


def _build_fallback_summary(scheme_name: str, row: dict) -> str:
    """
    Construct a simple human-readable summary from the scheme's fields.
    Used when Ollama is not available.
    """
    parts = [f"📋 {scheme_name}"]

    description = row.get("description", "")
    if description:
        parts.append(f"About: {description[:300]}")

    benefits = row.get("benefits", "")
    if benefits:
        parts.append(f"Benefits: {benefits[:200]}")

    eligibility = row.get("eligibility", "")
    if eligibility:
        parts.append(f"Who can apply: {eligibility[:200]}")

    application = row.get("application_process", "")
    if application:
        parts.append(f"How to apply: {application[:200]}")

    if len(parts) == 1:
        parts.append("Please refer to official government portals for full details.")

    return "\n\n".join(parts)


# =============================================================================
# 10. EXAMPLE USAGE  (run: python services/scheme_service.py)
# =============================================================================

if __name__ == "__main__":
    import pprint
    import sys

    # Use UTF-8 output on Windows so special characters don't crash
    if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
        import io
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

    print("=" * 65)
    print("  AI Farmer Assistant -- Scheme Service Demo")
    print("=" * 65)

    # -- Load Dataset ----------------------------------------------------------
    print("\n[1] Loading dataset...")
    df = load_scheme_dataset()
    print(f"    Loaded {len(df)} schemes | Columns: {list(df.columns)}")

    # -- Fuzzy Search ----------------------------------------------------------
    print("\n[2] Searching for 'crop insurance'...")
    results = search_schemes("crop insurance")
    if results:
        print(f"    {len(results)} result(s) found. First match:")
        pprint.pprint(results[0])
    else:
        print("    No results (add Kaggle CSV for richer data)")

    # -- Get by State ----------------------------------------------------------
    print("\n[3] Schemes for Tamil Nadu...")
    state_results = get_schemes_by_state("Tamil Nadu")
    print(f"    {len(state_results)} scheme(s) found")

    # -- Get by Category -------------------------------------------------------
    print("\n[4] Schemes in category 'insurance'...")
    cat_results = get_schemes_by_category("insurance")
    print(f"    {len(cat_results)} scheme(s) found")

    # -- Scheme Details --------------------------------------------------------
    print("\n[5] Details for 'PM Kisan'...")
    details = get_scheme_details("PM Kisan")
    pprint.pprint(details)

    # -- Farmer Profile Recommendation -----------------------------------------
    print("\n[6] Recommend schemes for a sample farmer profile...")
    sample_farmer_profile = {
        "state": "Tamil Nadu",           # Farmer's state
        "crop": "paddy",                 # Primary crop
        "land_size_acres": 1.5,          # Land holding in acres
        "irrigation": "rainfed",         # Irrigation status
        "income_category": "low",        # Low income / BPL
        "farmer_type": "small",          # Small / marginal / women / SC / ST
    }
    print("    Farmer profile:")
    pprint.pprint(sample_farmer_profile)
    recommendations = recommend_schemes_for_farmer(sample_farmer_profile)
    print(f"\n    {len(recommendations)} scheme(s) recommended. Top result:")
    if recommendations:
        pprint.pprint(recommendations[0])

    # -- Ollama Explanation (safe fallback if Ollama not running) --------------
    print("\n[7] Explain a scheme (Ollama optional -- using fallback if offline)...")
    target = recommendations[0] if recommendations else details
    explanation = explain_scheme_with_ollama(target)
    print(f"    Source: {explanation['source']}")
    print(f"    Explanation:\n{explanation['explanation']}")

    print("\n" + "=" * 65)
    print("Demo complete. All outputs are JSON-serialisable dicts/lists.")
    print("=" * 65)
