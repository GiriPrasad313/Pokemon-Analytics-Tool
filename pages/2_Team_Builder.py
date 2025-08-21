"""
Team Builder
Interactive team building with analysis and recommendations
"""

import streamlit as st
import sys
import os

# Add the project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from utils.team_builder import render_team_builder
from utils.common import load_pokemon_data, get_app_styles

# Page configuration
st.set_page_config(
    page_title="Team Builder - Pokemon Analytics",
    layout="wide"
)

# Apply custom styling
st.markdown(get_app_styles(), unsafe_allow_html=True)

def main():
    # Initialize session state for team persistence
    if 'selected_pokemon' not in st.session_state:
        st.session_state.selected_pokemon = []
    
    # Load data
    with st.spinner("Loading Pokémon data..."):
        pokemon_df, abilities_df, moves_df, pokemon_abilities, pokemon_moves = load_pokemon_data()
    
    # Render the team builder page
    render_team_builder(pokemon_df)

if __name__ == "__main__":
    main()
