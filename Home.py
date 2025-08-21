"""
Pokemon Analytics Dashboard - Data Overview
Professional Gen 1 Data Analysis & Team Building Tool
Perfect for academic presentations and advisor demos
"""

import streamlit as st
import sys
import os

# Add the project root to Python path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

from utils.data_overview import render_data_overview
from utils.common import load_pokemon_data, get_app_styles

# Page configuration
st.set_page_config(
    page_title="Pokemon Analytics Dashboard",
    layout="wide"
)

# Apply custom styling
st.markdown(get_app_styles(), unsafe_allow_html=True)

def main():
    # Load data
    with st.spinner("Loading Pokemon data..."):
        pokemon_df, abilities_df, moves_df, pokemon_abilities, pokemon_moves = load_pokemon_data()
    
    # Render the data overview page
    render_data_overview(pokemon_df, abilities_df, moves_df)

if __name__ == "__main__":
    main()
