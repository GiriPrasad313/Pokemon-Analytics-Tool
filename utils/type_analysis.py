"""
Type Analysis Page
Displays type power analysis and effectiveness matrix
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import requests


@st.cache_data
def get_type_power_analysis(pokemon_df):
    """Analyze type power rankings considering both type1 and type2"""
    # Create a list to store all type occurrences
    type_data = []
    
    # Process each Pokemon and their types
    for _, pokemon in pokemon_df.iterrows():
        # Add type1 data
        type_data.append({
            'type': pokemon['type1'],
            'base_stat_total': pokemon['base_stat_total'],
            'attack': pokemon['attack'],
            'sp_attack': pokemon['sp_attack'],
            'speed': pokemon['speed']
        })
        
        # Add type2 data if it exists
        if pd.notna(pokemon['type2']):
            type_data.append({
                'type': pokemon['type2'],
                'base_stat_total': pokemon['base_stat_total'],
                'attack': pokemon['attack'],
                'sp_attack': pokemon['sp_attack'],
                'speed': pokemon['speed']
            })
    
    # Convert to DataFrame and analyze
    type_df = pd.DataFrame(type_data)
    type_analysis = type_df.groupby('type').agg({
        'base_stat_total': ['mean', 'max', 'count'],
        'attack': 'mean',
        'sp_attack': 'mean',
        'speed': 'mean'
    }).round(1)
    
    type_analysis.columns = ['avg_bst', 'max_bst', 'count', 'avg_attack', 'avg_sp_attack', 'avg_speed']
    return type_analysis.sort_values('avg_bst', ascending=False).reset_index()


def create_type_power_chart(type_analysis):
    """Create interactive type power visualization with click functionality"""
    fig = px.bar(
        type_analysis, 
        x='type', 
        y='avg_bst',
        title='Average Base Stat Total by Type (Click bars for details)',
        color='avg_bst',
        color_continuous_scale='viridis',
        hover_data=['count', 'max_bst'],
        labels={'type': 'Pokémon Type', 'avg_bst': 'Average Base Stat Total'}
    )
    
    fig.update_layout(
        xaxis_tickangle=-45,
        height=500,
        showlegend=False
    )
    
    return fig


@st.dialog("Type Details")
def show_type_popup(selected_type, pokemon_df):
    """Show detailed popup for selected type"""
    # Filter Pokemon by selected type (considering both type1 and type2)
    type_pokemon = pokemon_df[
        (pokemon_df['type1'] == selected_type) | 
        (pokemon_df['type2'] == selected_type)
    ].copy()
    
    if type_pokemon.empty:
        st.error(f"No Pokémon found for type: {selected_type}")
        return
    
    st.subheader(f"{selected_type} Type Analysis")
    
    # Type statistics
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Pokémon", len(type_pokemon))
    with col2:
        avg_bst = type_pokemon['base_stat_total'].mean()
        st.metric("Average BST", f"{avg_bst:.0f}")
    with col3:
        st.metric("Max BST", int(type_pokemon['base_stat_total'].max()))
    with col4:
        st.metric("Min BST", int(type_pokemon['base_stat_total'].min()))
    
    # Top Pokemon of this type
    st.subheader(f"Top 5 {selected_type} Pokémon")
    top_pokemon = type_pokemon.nlargest(5, 'base_stat_total')[
        ['name', 'type1', 'type2', 'base_stat_total', 'attack', 'defense', 'hp']
    ].copy()
    
    # Display top Pokemon details inline
    for idx, pokemon in top_pokemon.iterrows():
        with st.expander(f"**{pokemon['name'].title()}** - BST: {pokemon['base_stat_total']}", expanded=False):
            col1, col2 = st.columns(2)
            with col1:
                type_display = pokemon['type1']
                if pd.notna(pokemon['type2']):
                    type_display += f"/{pokemon['type2']}"
                st.markdown(f"**Type:** <span style='color: white'>{type_display}</span>", unsafe_allow_html=True)
                st.markdown("**Base Stats:**", unsafe_allow_html=True)
                st.markdown(f"<span style='color: white'>• HP: {pokemon['hp']}</span>", unsafe_allow_html=True)
                st.markdown(f"<span style='color: white'>• Attack: {pokemon['attack']}</span>", unsafe_allow_html=True)
                st.markdown(f"<span style='color: white'>• Defense: {pokemon['defense']}</span>", unsafe_allow_html=True)
                if 'sp_attack' in pokemon:
                    st.markdown(f"<span style='color: white'>• Sp. Attack: {pokemon['sp_attack']}</span>", unsafe_allow_html=True)
                if 'sp_defense' in pokemon:
                    st.markdown(f"<span style='color: white'>• Sp. Defense: {pokemon['sp_defense']}</span>", unsafe_allow_html=True)
                if 'speed' in pokemon:
                    st.markdown(f"<span style='color: white'>• Speed: {pokemon['speed']}</span>", unsafe_allow_html=True)
            
            with col2:
                # Try to get Pokemon image from API
                try:
                    response = requests.get(f"http://localhost:5000/api/pokemon/{pokemon.get('id', pokemon['name'])}", timeout=2)
                    if response.status_code == 200:
                        api_data = response.json()
                        if 'sprites' in api_data and 'front_default' in api_data['sprites']:
                            st.image(api_data['sprites']['front_default'], width=100)
                        if 'height' in api_data and 'weight' in api_data:
                            st.write(f"**Height:** {api_data['height']/10:.1f} m")
                            st.write(f"**Weight:** {api_data['weight']/10:.1f} kg")
                except:
                    st.write("*Image unavailable*")
    
    # BST Distribution chart
    st.subheader(f"{selected_type} Type BST Distribution")
    fig = px.histogram(
        type_pokemon, 
        x='base_stat_total',
        title=f'{selected_type} Type Base Stat Total Distribution',
        nbins=15,
        color_discrete_sequence=['#636EFA']
    )
    fig.update_layout(
        xaxis_title="Base Stat Total",
        yaxis_title="Number of Pokémon",
        height=400
    )
    st.plotly_chart(fig, use_container_width=True)


def create_type_effectiveness_matrix():
    """Create Gen 1 type effectiveness matrix visualization with click functionality"""
    # Gen 1 types (excluding Dark and Steel which were added in Gen 2)
    types = ['Normal', 'Fire', 'Water', 'Electric', 'Grass', 'Ice', 'Fighting', 
             'Poison', 'Ground', 'Flying', 'Psychic', 'Bug', 'Rock', 'Ghost', 'Dragon']
    
    # Type effectiveness chart (attacking type vs defending type)
    # 2.0 = super effective, 1.0 = normal, 0.5 = not very effective, 0.0 = no effect
    effectiveness = {
        'Normal': [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 0.5, 0.0, 1.0],
        'Fire': [1.0, 0.5, 0.5, 1.0, 2.0, 2.0, 1.0, 1.0, 1.0, 1.0, 1.0, 2.0, 0.5, 1.0, 0.5],
        'Water': [1.0, 2.0, 0.5, 1.0, 0.5, 1.0, 1.0, 1.0, 2.0, 1.0, 1.0, 1.0, 2.0, 1.0, 0.5],
        'Electric': [1.0, 1.0, 2.0, 0.5, 0.5, 1.0, 1.0, 1.0, 0.0, 2.0, 1.0, 1.0, 1.0, 1.0, 0.5],
        'Grass': [1.0, 0.5, 2.0, 1.0, 0.5, 1.0, 1.0, 0.5, 2.0, 0.5, 1.0, 0.5, 2.0, 1.0, 0.5],
        'Ice': [1.0, 1.0, 0.5, 1.0, 2.0, 0.5, 1.0, 1.0, 2.0, 2.0, 1.0, 1.0, 1.0, 1.0, 2.0],
        'Fighting': [2.0, 1.0, 1.0, 1.0, 1.0, 2.0, 1.0, 0.5, 1.0, 0.5, 0.5, 0.5, 2.0, 0.0, 1.0],
        'Poison': [1.0, 1.0, 1.0, 1.0, 2.0, 1.0, 1.0, 0.5, 0.5, 1.0, 1.0, 2.0, 0.5, 0.5, 1.0],
        'Ground': [1.0, 2.0, 1.0, 2.0, 0.5, 1.0, 1.0, 2.0, 1.0, 0.0, 1.0, 0.5, 2.0, 1.0, 1.0],
        'Flying': [1.0, 1.0, 1.0, 0.5, 2.0, 1.0, 2.0, 1.0, 1.0, 1.0, 1.0, 2.0, 0.5, 1.0, 1.0],
        'Psychic': [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 2.0, 2.0, 1.0, 1.0, 0.5, 1.0, 1.0, 1.0, 1.0],
        'Bug': [1.0, 0.5, 1.0, 1.0, 2.0, 1.0, 0.5, 2.0, 1.0, 0.5, 2.0, 1.0, 1.0, 0.5, 1.0],
        'Rock': [1.0, 2.0, 1.0, 1.0, 1.0, 2.0, 0.5, 1.0, 0.5, 2.0, 1.0, 2.0, 1.0, 1.0, 1.0],
        'Ghost': [0.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 0.0, 1.0, 1.0, 2.0, 1.0],
        'Dragon': [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 2.0]
    }
    
    # Create matrix
    matrix = np.array([effectiveness[attack_type] for attack_type in types])
    
    # Create heatmap
    fig = go.Figure(data=go.Heatmap(
        z=matrix,
        x=types,
        y=types,
        colorscale='RdYlGn_r',
        text=matrix,
        texttemplate="%{text}",
        textfont={"size": 10},
        hovertemplate='<b>%{y}</b> attacking <b>%{x}</b><br>Effectiveness: %{z}x<extra></extra>',
        zmin=0,
        zmax=2
    ))
    
    fig.update_layout(
        title="Type Effectiveness Matrix (Gen 1)",
        xaxis_title="Defending Type",
        yaxis_title="Attacking Type",
        height=600,
        width=800
    )
    
    return fig


def render_type_analysis(pokemon_df):
    """Render the type analysis page"""
    st.header("Type Power Analysis")
    
    # Type analysis
    type_analysis = get_type_power_analysis(pokemon_df)
    
    # Winner announcement
    strongest_type = type_analysis.iloc[0]
    st.success(f"**Most Powerful Type: {strongest_type['type'].upper()}**")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Average BST", f"{strongest_type['avg_bst']:.1f}")
    with col2:
        st.metric("Pokémon Count", int(strongest_type['count']))
    with col3:
        st.metric("Max BST", int(strongest_type['max_bst']))
    
    # Type power chart with interactivity
    type_chart = create_type_power_chart(type_analysis)
    
    # Display chart and handle clicks
    chart_clicked = st.plotly_chart(type_chart, use_container_width=True, on_select="rerun")
    
    # Handle chart click events
    if chart_clicked and 'selection' in chart_clicked and chart_clicked['selection']['points']:
        clicked_point = chart_clicked['selection']['points'][0]
        if 'x' in clicked_point:
            selected_type = clicked_point['x']
            show_type_popup(selected_type, pokemon_df)
    
    # Detailed rankings
    st.subheader("Complete Type Rankings")
    st.dataframe(
        type_analysis[['type', 'avg_bst', 'count', 'max_bst', 'avg_attack', 'avg_sp_attack']].rename(columns={
            'type': 'Type',
            'avg_bst': 'Avg BST',
            'count': 'Count',
            'max_bst': 'Max BST',
            'avg_attack': 'Avg Attack',
            'avg_sp_attack': 'Avg Sp.Attack'
        }),
        hide_index=True
    )
    
    # Type Effectiveness Matrix
    st.subheader("Type Effectiveness Matrix")
    effectiveness_matrix = create_type_effectiveness_matrix()
    
    # Display matrix and handle clicks
    matrix_clicked = st.plotly_chart(effectiveness_matrix, use_container_width=True, on_select="rerun")
    
    # Handle matrix click events
    if matrix_clicked and 'selection' in matrix_clicked and matrix_clicked['selection']['points']:
        clicked_point = matrix_clicked['selection']['points'][0]
        if 'x' in clicked_point and 'y' in clicked_point:
            defending_type = clicked_point['x']
            attacking_type = clicked_point['y']
            
            # Show popup for the defending type (more relevant for analysis)
            show_type_popup(defending_type, pokemon_df)
