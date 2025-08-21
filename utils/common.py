"""
Shared utilities and data loading functions
"""

import streamlit as st
import pandas as pd
import sqlite3


@st.cache_data
def load_pokemon_data():
    """Load Pokémon data from database"""
    conn = sqlite3.connect('pokefresh.db')
    
    # Load main datasets
    pokemon_df = pd.read_sql_query("SELECT * FROM pokemon WHERE generation = 1 ORDER BY id", conn)
    abilities_df = pd.read_sql_query("SELECT * FROM abilities", conn)
    moves_df = pd.read_sql_query("SELECT * FROM moves", conn)
    
    # Load relationships
    pokemon_abilities = pd.read_sql_query("""
        SELECT pa.pokemon_id, pa.ability_id, pa.is_hidden, a.name as ability_name 
        FROM pokemon_abilities pa 
        JOIN abilities a ON pa.ability_id = a.id
    """, conn)
    
    pokemon_moves = pd.read_sql_query("""
        SELECT pm.pokemon_id, pm.move_id, pm.learn_method, m.name as move_name, m.power, m.type
        FROM pokemon_moves pm 
        JOIN moves m ON pm.move_id = m.id
        WHERE pm.version_group = 'red-blue'
    """, conn)
    
    conn.close()
    
    return pokemon_df, abilities_df, moves_df, pokemon_abilities, pokemon_moves


def get_app_styles():
    """Return the CSS styles for the application"""
    return """
<style>
    .main > div {
        padding-top: 2rem;
    }
    
    /* Fix metric cards with proper backgrounds and text contrast */
    .stMetric {
        background-color: #f8f9fa !important;
        border: 1px solid #dee2e6 !important;
        padding: 1.2rem !important;
        border-radius: 0.5rem !important;
        box-shadow: 0 2px 8px rgba(0,0,0,0.08) !important;
    }
    
    .stMetric > div {
        background-color: #f8f9fa !important;
        color: #2c3e50 !important;
    }
    
    .stMetric [data-testid="metric-container"] {
        background-color: #f8f9fa !important;
        border: 1px solid #dee2e6 !important;
        padding: 1rem !important;
        border-radius: 0.5rem !important;
        color: #2c3e50 !important;
    }
    
    .stMetric [data-testid="metric-container"] > div {
        background-color: #f8f9fa !important;
        color: #2c3e50 !important;
    }
    
    .stMetric label {
        color: #495057 !important;
        font-weight: 600 !important;
    }
    
    .stMetric [data-testid="metric-container"] [data-testid="metric-value"] {
        color: #2c3e50 !important;
        font-weight: bold !important;
    }
    
    .stMetric [data-testid="metric-container"] [data-testid="metric-delta"] {
        color: #6c757d !important;
    }
    
    /* Fix all potential metric-related classes */
    .st-emotion-cache-10klw3m {
        background-color: #f8f9fa !important;
        color: #2c3e50 !important;
    }
    
    .st-emotion-cache-10klw3m e1xhnmc50 {
        background-color: #f8f9fa !important;
        color: #2c3e50 !important;
    }
    
    /* Fix other elements */
    .stSelectbox > div > div {
        background-color: white;
    }
    
    /* Make selectbox behave like pure dropdown */
    .stSelectbox input {
        cursor: pointer !important;
        caret-color: transparent !important;
        color: #2c3e50 !important;
    }
    
    .stSelectbox input:focus {
        caret-color: transparent !important;
        color: #2c3e50 !important;
    }
    
    /* Fix selectbox text color */
    .stSelectbox div[data-baseweb="select"] {
        color: #2c3e50 !important;
    }
    
    .stSelectbox div[data-baseweb="select"] > div {
        color: #2c3e50 !important;
    }
    
    /* Fix dropdown options text color */
    .stSelectbox ul {
        color: #2c3e50 !important;
    }
    
    .stSelectbox li {
        color: #2c3e50 !important;
    }
    
    h1 {
        color: #2c3e50;
        border-bottom: 3px solid #3498db;
        padding-bottom: 0.5rem;
    }
    
    h2 {
        color: #2c3e50;
        margin-top: 2rem;
    }
    
    h3 {
        color: #34495e;
    }
    
    .insight-box {
        background-color: #f8f9fa;
        border-left: 4px solid #3498db;
        padding: 1.5rem;
        margin: 1.5rem 0;
        border-radius: 0.25rem;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
        color: #2c3e50;
    }
    
    .stDataFrame {
        border: 1px solid #dee2e6;
        border-radius: 0.5rem;
    }
    
    /* Fix success/info boxes */
    .stSuccess {
        background-color: #d4edda !important;
        border: 1px solid #c3e6cb !important;
        color: #155724 !important;
    }
    
    .stInfo {
        background-color: #d1ecf1 !important;
        border: 1px solid #bee5eb !important;
        color: #0c5460 !important;
    }
    
    /* Ensure all text is readable */
    .stMarkdown {
        color: #2c3e50;
    }
</style>
"""
