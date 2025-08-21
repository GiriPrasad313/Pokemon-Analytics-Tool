"""
Type Analysis
Displays type power analysis and effectiveness matrix
"""

import streamlit as st
import sys
import os

# Add the project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from utils.type_analysis import render_type_analysis
from utils.common import load_pokemon_data, get_app_styles

# Page configuration
st.set_page_config(
    page_title="Type Analysis - Pokemon Analytics",
    layout="wide"
)

# Apply custom styling
st.markdown(get_app_styles(), unsafe_allow_html=True)

def main():
    # Load data
    with st.spinner("Loading Pokemon data..."):
        pokemon_df, abilities_df, moves_df, pokemon_abilities, pokemon_moves = load_pokemon_data()
    
    # Render the type analysis page
    render_type_analysis(pokemon_df)

if __name__ == "__main__":
    main()
