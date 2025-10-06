# iTunes Music ETL Pipeline

## Project Overview
Complete ETL (Extract, Transform, Load) pipeline that extracts music data from the iTunes Search API, cleans and processes it, then loads it into a SQLite database for analysis.

## Data Source
**API**: iTunes Search API (`https://itunes.apple.com/search`)
- **Type**: Live REST API (no authentication required)
- **Data Type**: Music metadata (track info, pricing, artist details)
- **NOT Music Files**: Returns track information, not actual audio downloads
- **Genres Analyzed**: Reggae, Hip-hop, Dancehall, Afrobeats, Soca
- **Data Returned**: Track names, artists, album info, prices, release dates

### API Testing Examples

#### Postman Testing (Recommended for Presentations)
**Best tool for demonstrating API responses during presentations.**

1. **Open Postman and create GET request:**
   ```
   https://itunes.apple.com/search?term=reggae&media=music&entity=song&limit=3
   ```

2. **Shows formatted JSON response** - Clean, readable data structure

3. **Try other genres in Postman:**
   ```
   https://itunes.apple.com/search?term=hip%20hop&media=music&entity=song&limit=3
   https://itunes.apple.com/search?term=dancehall&media=music&entity=song&limit=3
   ```

#### Browser Testing (Alternative)
**Note**: Browser will download JSON files - open downloaded files to view.

#### Terminal Testing (Alternative)
```bash
# Test with curl command (displays in terminal)
curl "https://itunes.apple.com/search?term=reggae&media=music&entity=song&limit=2"
```

#### Presentation Flow
1. **Show browser download** - "This is the raw JSON data my pipeline processes"
2. **Open downloaded file** - "74 tracks of messy data like this..."
3. **Run pipeline** - "Watch it transform into clean business intelligence"
4. **Query database** - "Now we can answer business questions easily"

### Search Parameters Used
- `term` - Search query (reggae, hip hop, dancehall, afrobeats, soca)
- `media=music` - Only music results (not movies/apps)
- `entity=song` - Individual tracks (not albums/artists)
- `limit=15` - Number of results per genre (75 total tracks)

#### Why limit=15?
**Not iTunes requirement** - iTunes API allows up to 200 results per request. I chose 15 because:
- **Manageable dataset**: 75 total tracks (15 × 5 genres) for focused analysis
- **Quality over quantity**: Smaller dataset allows deeper examination of each track
- **Performance**: Faster API calls and processing for demonstration purposes
- **Presentation clarity**: Easier to show meaningful results without overwhelming data
- **Free API consideration**: Reduces API load (though iTunes doesn't charge for basic usage)

## Business Questions
Our ETL pipeline answers multiple business questions:

### Primary Question (Drives our filtering logic)
**"Which music tracks are premium-priced (over $1.50) across Caribbean and African genres?"**

### Additional Business Questions
1. **Genre Distribution**: "Which Caribbean/African genres have the most representation on iTunes?"
2. **Artist Popularity**: "Which artists dominate these genre categories?"
3. **Pricing Strategy**: "What's the average price point for Caribbean vs African music?"
4. **Release Patterns**: "When were most tracks in these genres released?"
5. **Market Coverage**: "How well does iTunes cover non-mainstream music genres?"

### Business Value
This analysis helps:
- **Streaming Platforms**: Understand pricing strategies for world music
- **Record Labels**: Identify market opportunities in underrepresented genres
- **Artists**: Benchmark pricing against similar genre content
- **Music Researchers**: Study global music distribution patterns

## Data Cleaning Steps Performed

### 1. Structural Cleaning
- **Column Standardization**: Converted all camelCase column names to snake_case format
- **Whitespace Removal**: Stripped leading/trailing whitespace from all string columns
- **Data Flattening**: Used `pandas.json_normalize()` to flatten nested JSON API response

### 2. Data Quality Handling
- **Missing Critical Data**: Removed rows missing essential fields (artist_name, track_name)
- **Price Imputation**: Filled missing track prices with median price value
- **Data Type Conversion**: Ensured proper numeric formatting for prices and timestamps

### 3. Business Logic Filtering
- **Premium Track Identification**: Added `is_premium` boolean flag for tracks priced over $1.50
- **Genre Focus**: Filtered data to Caribbean and African music genres only
- **Data Validation**: Ensured final dataset contains valid, complete records

## Database Schema
**Table**: `music_tracks`
**Key Columns**:
- `track_id`: Unique identifier
- `artist_name`: Artist/performer name
- `track_name`: Song title
- `album_name`: Album title
- `primary_genre_name`: Music genre
- `track_price`: Price in USD
- `is_premium`: Boolean flag (price > $1.50)
- `release_date`: Release timestamp
- `track_time_minutes`: Duration in minutes

## Setup and Usage

### Prerequisites
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Run Pipeline
```bash
python3 itunes_pipeline.py
```

### View Results
- **Database**: `itunes_data.db`
- **Table**: `music_tracks`
- **VS Code**: Install SQLite Viewer extension to browse data

## Presentation Commands

### 1. Show Project Structure
```bash
ls -la  # Show all project files
cat README.md | head -15  # Show business question
```

### 2. Demo Live Pipeline
```bash
python3 itunes_pipeline.py  # Run complete ETL with colors
```

### 3. Verify Database Results
```bash
# Quick SQLite queries to show results
sqlite3 itunes_data.db "SELECT COUNT(*) FROM music_tracks;"
sqlite3 itunes_data.db "SELECT artist_name, track_name, is_premium FROM music_tracks LIMIT 5;"
sqlite3 itunes_data.db "SELECT primary_genre_name, COUNT(*) FROM music_tracks GROUP BY primary_genre_name;"
```

### 4. Show Technical Implementation
```bash
# Show required function signatures
grep -n "def extract\|def transform\|def load" itunes_pipeline.py

# Show utilities module
cat utilities/camel_to_snake.py

# Show requirements
cat requirements.txt
```

### 5. Demonstrate Business Analysis
```bash
# Answer Business Question 1: Premium tracks analysis
sqlite3 itunes_data.db "SELECT COUNT(*) as premium_count FROM music_tracks WHERE is_premium = 1;"

# Answer Business Question 2: Genre distribution
sqlite3 itunes_data.db "SELECT primary_genre_name, COUNT(*) as track_count FROM music_tracks GROUP BY primary_genre_name ORDER BY track_count DESC;"

# Answer Business Question 3: Top artists by track count
sqlite3 itunes_data.db "SELECT artist_name, COUNT(*) as tracks FROM music_tracks GROUP BY artist_name ORDER BY tracks DESC LIMIT 5;"

# Answer Business Question 4: Pricing analysis
sqlite3 itunes_data.db "SELECT primary_genre_name, ROUND(AVG(track_price), 2) as avg_price FROM music_tracks GROUP BY primary_genre_name;"

# Answer Business Question 5: Most expensive tracks
sqlite3 itunes_data.db "SELECT artist_name, track_name, track_price FROM music_tracks ORDER BY track_price DESC LIMIT 3;"
```

## Project Structure
```
itunes-etl-project/
├── itunes_pipeline.py    # Main ETL script
├── utilities/
│   ├── __init__.py
│   └── camel_to_snake.py # Snake case conversion utility
├── itunes_data.db        # SQLite database (generated)
├── requirements.txt      # Dependencies
├── .env                  # Environment configuration
└── README.md            # This file
```

## Future Enhancement Ideas

### Additional Features I Would Like to Implement
- **Top Artist Analysis**: Search for the highest-selling artist in each selected genre
- **Album Sales Rankings**: Identify which artist sold the most albums within each genre category
- **Genre Comparison**: Compare pricing and popularity metrics across different music genres
- **Release Date Analytics**: Track which time periods produced the most successful releases

### API Testing Challenges & Solutions

#### Browser JSON Viewing Issues
**Challenge**: When testing the iTunes API directly in browsers, the JSON data downloads as files instead of displaying inline. This happens because Apple implements security measures that force downloads rather than direct JSON viewing.

**Why Apple Does This**:
- **CSRF Protection**: Prevents cross-site request forgery attacks
- **Content Security Policy**: Blocks potential XSS vulnerabilities
- **User Privacy**: Limits unauthorized data access from malicious websites
- **API Rate Limiting**: Encourages proper API usage through applications rather than direct browser access

**Solution Used**: **Postman API Testing**
- Provides clean, formatted JSON responses
- Better visualization of nested data structures
- Ability to save and organize different genre searches
- Professional presentation format for demonstrations
- No security restrictions that browsers impose

#### Development Workflow Impact
Using Postman allowed me to:
1. **Test API endpoints efficiently** before coding
2. **Understand JSON structure** for proper data extraction
3. **Verify different genre searches** worked correctly
4. **Debug API parameters** without writing code first

## ETL Pipeline Code Breakdown

### EXTRACT Phase (Lines 55-96)
- **Function**: `extract(source)`
- **Purpose**: Fetches raw JSON data from iTunes API
- **Implementation**: Loops through 5 genres (reggae, hip-hop, dancehall, afrobeats, soca)
- **API Parameters**: `term`, `media=music`, `entity=song`, `limit=15`
- **Output**: List of 75 track dictionaries (15 per genre)

### TRANSFORM Phase (Lines 98-162)
- **Function**: `transform(raw_data)`
- **Purpose**: Cleans and processes raw JSON into structured data
- **Key Operations**:
  - `pd.json_normalize()` - Flattens nested JSON structure
  - `camel_to_snake()` - Converts column names (trackName → track_name)
  - `.str.strip()` - Removes whitespace from string columns
  - `.dropna()` - Removes tracks missing artist/track names
  - `.fillna()` - Fills missing prices with median value
  - Boolean filtering - Creates `is_premium` flag for tracks > $1.50

### LOAD Phase (Lines 164-174)
- **Function**: `load(clean_df, db_file, table_name)`
- **Purpose**: Saves processed data to SQLite database
- **Implementation**: `df.to_sql()` with `if_exists='replace'`
- **Output**: `itunes_data.db` with `music_tracks` table

### Main Orchestration (Lines 176-215)
- **Function**: `main()`
- **Purpose**: Coordinates complete ETL pipeline execution
- **Features**: Colored terminal output, error handling, sample data preview
- **Professional Touch**: Progress indicators and success/error messages

## Sample Output
The pipeline typically processes 60-75 tracks across all genres, identifying premium content and providing insights into Caribbean and African music pricing patterns.