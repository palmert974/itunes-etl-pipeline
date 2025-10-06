"""
iTunes API ETL Mini-Project
Complete ETL Pipeline: iTunes Search API → Pandas → SQLite Database
"""

from typing import List, Dict, Any
from pandas import DataFrame

import pandas as pd
import requests
from requests.exceptions import HTTPError

from utilities import camel_to_snake  # Teacher's module pattern
import sqlite3

from dotenv import load_dotenv
from os import environ

# Terminal colors for better output
class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    PURPLE = '\033[95m'
    CYAN = '\033[96m'
    WHITE = '\033[97m'
    BOLD = '\033[1m'
    END = '\033[0m'

def print_success(message):
    print(f"{Colors.GREEN}✅ {message}{Colors.END}")

def print_error(message):
    print(f"{Colors.RED}❌ {message}{Colors.END}")

def print_info(message):
    print(f"{Colors.BLUE}ℹ️  {message}{Colors.END}")

def print_warning(message):
    print(f"{Colors.YELLOW}⚠️  {message}{Colors.END}")

def print_header(message):
    print(f"{Colors.BOLD}{Colors.PURPLE}🎵 {message}{Colors.END}")

load_dotenv()
print(environ.get("ITUNES_API_KEY", "No API key needed"))

# Constants
ITUNES_ENDPOINT = "https://itunes.apple.com/search"
DB_PATH = "itunes_data.db"
TABLE_NAME = "music_tracks"


def extract(source) -> List[Dict[str, Any]] | None:
    """Fetches data from the API and returns the raw data (JSON/list)."""
    # REQUIREMENT: Required function signature
    try:
        # Extract all genre data as specified in main()
        all_tracks = []
        genre_searches = [
            ("reggae", "reggae"),
            ("hip hop", "hip-hop"),
            ("dancehall", "dancehall"),
            ("afrobeats", "afrobeats"),
            ("soca", "soca")
        ]

        for search_term, genre_name in genre_searches:
            print(f"Extracting {genre_name} music: {search_term}")

            params = {
                "term": search_term,
                "media": "music",
                "entity": "song",
                "limit": 15
            }

            response = requests.get(source, params=params)
            response.raise_for_status()

            api_data = response.json()
            results = api_data.get("results", [])
            print(f"Found {len(results)} tracks for '{search_term}'")

            all_tracks.extend(results)

        return all_tracks

    except HTTPError as e:
        print(f"Error: {e.response.status_code}")
        return None
    except Exception as e:
        print(f"Error: {e}")
        return None


def transform(raw_data) -> DataFrame:
    """Performs all necessary cleaning and processing on the data."""
    # REQUIREMENT: Required function signature

    if not raw_data:
        return pd.DataFrame()

    print(f"=== TRANSFORM: Processing {len(raw_data)} tracks ===")

    # REQUIREMENT: Flattening nested data
    df = pd.json_normalize(raw_data)

    # Select key columns for music analysis
    key_columns = [
        'trackId', 'artistName', 'trackName', 'albumName',
        'primaryGenreName', 'releaseDate', 'trackPrice',
        'currency', 'trackTimeMillis', 'country', 'artworkUrl100'
    ]

    # Keep only columns that exist
    available_columns = [col for col in key_columns if col in df.columns]
    df = df[available_columns]

    # REQUIREMENT 1: Structural Cleaning
    print("Step 1: Converting to snake_case and stripping whitespace")
    df.columns = [camel_to_snake(col) for col in df.columns]  # snake_case headers

    # Strip whitespace from string columns
    string_columns = df.select_dtypes(include=['object']).columns
    for col in string_columns:
        df[col] = df[col].astype(str).str.strip()

    # REQUIREMENT 2: Data Quality Handling
    print("Step 2: Handling missing data")
    initial_count = len(df)

    # Remove rows where critical fields are missing
    df = df.dropna(subset=['artist_name', 'track_name'])  # dropna() requirement

    # Fill missing prices with median price
    if 'track_price' in df.columns:
        df['track_price'] = pd.to_numeric(df['track_price'], errors='coerce')
        median_price = df['track_price'].median()
        df['track_price'] = df['track_price'].fillna(median_price)  # fillna() requirement

    print(f"Removed {initial_count - len(df)} rows with missing critical data")

    # REQUIREMENT 3: Data Filtering (Business Question)
    print("Step 3: Filtering for premium tracks (price > $1.50)")
    if 'track_price' in df.columns:
        premium_tracks = df[df['track_price'] > 1.50]  # Boolean filter requirement
        print(f"Found {len(premium_tracks)} premium tracks out of {len(df)} total")
        # Keep all data but add premium flag
        df['is_premium'] = df['track_price'] > 1.50

    # Additional data processing
    if 'release_date' in df.columns:
        df['release_date'] = pd.to_datetime(df['release_date'], errors='coerce')

    if 'track_time_millis' in df.columns:
        df['track_time_minutes'] = df['track_time_millis'] / 60000

    print(f"Final transformed dataset: {len(df)} tracks")
    return df


def load(clean_df, db_file, table_name) -> None:
    """Connects to the database and loads the data."""
    # REQUIREMENT: Required function signature

    print(f"=== LOAD: Saving to database ===")

    with sqlite3.connect(db_file) as conn:
        clean_df.to_sql(table_name, conn, if_exists="replace", index=False)  # SQLite requirement

    print(f"Loaded {len(clean_df)} tracks into {db_file}:{table_name}")


def main():
    """Coordinates the ETL pipeline by calling extract -> transform -> load."""

    print_header("iTunes Music ETL Pipeline")

    # Extract
    print_header("\nEXTRACT PHASE")
    raw_data = extract(ITUNES_ENDPOINT)

    if not raw_data:
        print_error("No data extracted. Aborting...")
        return

    print_success(f"Successfully extracted {len(raw_data)} tracks")

    # Transform
    print_header("\nTRANSFORM PHASE")
    clean_df = transform(raw_data)

    if clean_df.empty:
        print_error("No data to load. Aborting...")
        return

    print_success(f"Successfully transformed {len(clean_df)} tracks")

    # Load
    print_header("\nLOAD PHASE")
    load(clean_df, DB_PATH, TABLE_NAME)

    print_success(f"Pipeline completed successfully!")
    print_info(f"Database: {DB_PATH}")
    print_info(f"Sample data:")
    if len(clean_df) > 0:
        sample_cols = ['artist_name', 'track_name', 'primary_genre_name', 'is_premium']
        available_cols = [col for col in sample_cols if col in clean_df.columns]
        print(clean_df[available_cols].head())


if __name__ == "__main__":
    main()