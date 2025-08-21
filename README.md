# Pokémon Analytics Dashboard

A Streamlit-based interactive dashboard for Generation 1 Pokémon data analysis and team building.

## Quick Start

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Launch the dashboard:
   ```bash
   streamlit run Home.py
   ```
   
   Or use the launch script:
   ```bash
   launch.bat
   ```

## Features

- **Home**: Data overview with interactive charts
- **Type Analysis**: Type effectiveness analysis and power rankings
- **Team Builder**: Build and analyze Pokémon teams with move recommendations

## Project Structure

```
pokefresh/
├── Home.py                    # Main Streamlit app entry point
├── launch.bat                 # Launch script
├── pokefresh.db              # SQLite database with Pokémon data
├── requirements.txt          # Python dependencies
├── scrape_pokemondb.py       # Data scraping utilities
├── pages/                    # Streamlit pages
│   ├── 1_Type_Analysis.py
│   └── 2_Team_Builder.py
├── utils/                    # Utility functions
├── src/team_builder/         # Core team analysis engine
├── config/                   # Configuration files
├── data/raw/                 # Raw CSV data files
├── scripts/                  # Database setup scripts
└── reports/                  # Project documentation
```

## Database

The application uses a pre-built SQLite database (`pokefresh.db`) containing Generation 1 Pokémon data including:
- Pokémon stats and types
- Move data with power and type information
- Type effectiveness relationships

## Development

To set up the database from scratch, run:
```bash
python scripts/setup_database.py
```

The data can be refreshed using:
```bash
python scripts/collect_data.py
```

## Testing

Basic test suites are available to validate functionality:

```bash
# Run all tests
python tests/run_tests.py

# Or use the batch file
run_tests.bat
```

Tests cover:
- Database connectivity and data loading
- Core team analysis functionality  
- Performance validation
- Utility functions

See `tests/README.md` for detailed testing documentation.
