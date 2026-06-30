"""
iTunes Music ETL Pipeline
Extracts music data from iTunes Search API across 5 genres,
transforms and normalizes with pandas, loads into SQLite for BI queries.
"""

import sqlite3
from typing import List, Dict, Any

import pandas as pd
import requests
from pandas import DataFrame
from requests.exceptions import HTTPError

from utilities import camel_to_snake

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

ITUNES_ENDPOINT = "https://itunes.apple.com/search"
DB_PATH = "itunes_data.db"
TABLE_NAME = "music_tracks"

GENRE_SEARCHES = [
    ("reggae",    "reggae"),
    ("hip hop",   "hip-hop"),
    ("dancehall", "dancehall"),
    ("afrobeats", "afrobeats"),
    ("soca",      "soca"),
]

KEY_COLUMNS = [
    "trackId", "artistName", "trackName", "albumName",
    "primaryGenreName", "releaseDate", "trackPrice",
    "currency", "trackTimeMillis", "country", "artworkUrl100",
]

# ---------------------------------------------------------------------------
# Terminal output helpers
# ---------------------------------------------------------------------------


class Colors:
    GREEN  = "\033[92m"
    RED    = "\033[91m"
    YELLOW = "\033[93m"
    BLUE   = "\033[94m"
    PURPLE = "\033[95m"
    BOLD   = "\033[1m"
    END    = "\033[0m"


def print_success(message: str) -> None:
    print(f"{Colors.GREEN}✅ {message}{Colors.END}")


def print_error(message: str) -> None:
    print(f"{Colors.RED}❌ {message}{Colors.END}")


def print_info(message: str) -> None:
    print(f"{Colors.BLUE}ℹ️  {message}{Colors.END}")


def print_header(message: str) -> None:
    print(f"{Colors.BOLD}{Colors.PURPLE}🎵 {message}{Colors.END}")


# ---------------------------------------------------------------------------
# ETL functions
# ---------------------------------------------------------------------------


def extract(source: str) -> List[Dict[str, Any]] | None:
    """Fetch raw track data from iTunes Search API across all target genres."""
    all_tracks = []

    try:
        for search_term, genre_label in GENRE_SEARCHES:
            params = {
                "term":   search_term,
                "media":  "music",
                "entity": "song",
                "limit":  15,
            }

            response = requests.get(source, params=params)
            response.raise_for_status()

            results = response.json().get("results", [])
            print_info(f"Extracted {len(results)} tracks for '{genre_label}'")
            all_tracks.extend(results)

        return all_tracks

    except HTTPError as e:
        print_error(f"HTTP {e.response.status_code} — extraction failed")
        return None
    except Exception as e:
        print_error(f"Unexpected error during extraction: {e}")
        return None


def transform(raw_data: List[Dict[str, Any]]) -> DataFrame:
    """Clean, normalize, and enrich raw iTunes API data."""
    if not raw_data:
        return pd.DataFrame()

    print_info(f"Processing {len(raw_data)} raw tracks")

    df = pd.json_normalize(raw_data)

    # Keep only relevant columns that exist in the response
    available_columns = [col for col in KEY_COLUMNS if col in df.columns]
    df = df[available_columns]

    # Normalize column names to snake_case
    df.columns = [camel_to_snake(col) for col in df.columns]

    # Strip whitespace from all string fields
    string_cols = df.select_dtypes(include=["object"]).columns
    for col in string_cols:
        df[col] = df[col].astype(str).str.strip()

    # Drop rows missing essential identity fields
    initial_count = len(df)
    df = df.dropna(subset=["artist_name", "track_name"])
    dropped = initial_count - len(df)
    if dropped:
        print_info(f"Dropped {dropped} rows with missing artist/track name")

    # Normalize track price; fill nulls with median
    if "track_price" in df.columns:
        df["track_price"] = pd.to_numeric(df["track_price"], errors="coerce")
        median_price = df["track_price"].median()
        df["track_price"] = df["track_price"].fillna(median_price)
        df["is_premium"] = df["track_price"] > 1.50

    # Parse release date to datetime
    if "release_date" in df.columns:
        df["release_date"] = pd.to_datetime(df["release_date"], errors="coerce")

    # Add human-readable track duration in minutes
    if "track_time_millis" in df.columns:
        df["track_time_minutes"] = (df["track_time_millis"] / 60_000).round(2)

    print_info(f"Transform complete — {len(df)} clean tracks ready to load")
    return df


def load(clean_df: DataFrame, db_file: str, table_name: str) -> None:
    """Load the cleaned DataFrame into a SQLite database."""
    with sqlite3.connect(db_file) as conn:
        clean_df.to_sql(table_name, conn, if_exists="replace", index=False)

    print_info(f"Loaded {len(clean_df)} rows → {db_file} ({table_name})")


# ---------------------------------------------------------------------------
# Pipeline entry point
# ---------------------------------------------------------------------------


def main() -> None:
    """Run the full ETL pipeline: extract → transform → load."""
    print_header("iTunes Music ETL Pipeline")

    print_header("\nEXTRACT")
    raw_data = extract(ITUNES_ENDPOINT)

    if not raw_data:
        print_error("Extraction returned no data. Aborting.")
        return

    print_success(f"Extracted {len(raw_data)} tracks across {len(GENRE_SEARCHES)} genres")

    print_header("\nTRANSFORM")
    clean_df = transform(raw_data)

    if clean_df.empty:
        print_error("Transform produced an empty DataFrame. Aborting.")
        return

    print_success(f"Transformed {len(clean_df)} clean tracks")

    print_header("\nLOAD")
    load(clean_df, DB_PATH, TABLE_NAME)
    print_success("Pipeline completed successfully!")

    # Preview
    preview_cols = ["artist_name", "track_name", "primary_genre_name", "is_premium"]
    available = [c for c in preview_cols if c in clean_df.columns]
    print_info("Sample output:")
    print(clean_df[available].head(10).to_string(index=False))


if __name__ == "__main__":
    main()
