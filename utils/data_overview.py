"""
Data Overview Page - Minimal design with interactive charts
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests


def fetch_pokemon_details(pokemon_name):
    """Fetch detailed Pokemon information from the local API or PokeAPI as fallback"""
    try:
        # Clean the pokemon name for API call
        clean_name = pokemon_name.lower().replace(' ', '-').replace('.', '')
        
        # Try local API first
        local_api_url = f"http://localhost:5000/api/pokemon/{clean_name}"
        try:
            response = requests.get(local_api_url, timeout=2)
            if response.status_code == 200:
                return response.json()
        except requests.exceptions.ConnectionError:
            # Local API not available, fall back to PokeAPI
            pass
        
        # Fallback to PokeAPI
        pokeapi_url = f"https://pokeapi.co/api/v2/pokemon/{clean_name}"
        response = requests.get(pokeapi_url, timeout=5)
        if response.status_code == 200:
            return response.json()
        else:
            return None
            
    except Exception as e:
        st.error(f"Error fetching Pokemon data: {str(e)}")
        return None


def display_type_pokemon_sidebar(pokemon_df, selected_type):
    """Display all Pokemon of a selected type in sidebar"""
    # Get Pokemon of this type (check both type1 and type2)
    type_pokemon = pokemon_df[
        (pokemon_df['type1'] == selected_type) | 
        (pokemon_df['type2'] == selected_type)
    ]
    
    st.sidebar.markdown(f'<h1 style="color: white;">{selected_type.title()} Type Pokemon</h1>', unsafe_allow_html=True)
    
    # Type summary stats
    st.sidebar.markdown('<h3 style="color: white;">Type Summary</h3>', unsafe_allow_html=True)
    col1, col2 = st.sidebar.columns(2)
    with col1:
        st.sidebar.metric("Count", len(type_pokemon))
    with col2:
        st.sidebar.metric("Avg BST", f"{type_pokemon['base_stat_total'].mean():.0f}")
    
    # Top 3 strongest Pokemon of this type
    st.sidebar.markdown('<h3 style="color: white;">Top 3 Strongest</h3>', unsafe_allow_html=True)
    top_3 = type_pokemon.nlargest(3, 'base_stat_total')
    
    for i, (_, pokemon) in enumerate(top_3.iterrows(), 1):
        st.sidebar.markdown(
            f'<p style="color: white;"><strong>{i}. {pokemon["name"].title()}</strong><br>'
            f'BST: {int(pokemon["base_stat_total"])}<br>'
            f'Type: {pokemon["type1"].title()}'
            f'{" / " + pokemon["type2"].title() if pd.notna(pokemon.get("type2")) else ""}</p>',
            unsafe_allow_html=True
        )
    
    # All Pokemon of this type (scrollable list)
    st.sidebar.markdown('<h3 style="color: white;">All Pokemon</h3>', unsafe_allow_html=True)
    
    # Sort by BST descending
    sorted_pokemon = type_pokemon.sort_values('base_stat_total', ascending=False)
    
    # Create a more compact display
    pokemon_list = []
    for _, pokemon in sorted_pokemon.iterrows():
        type2_str = f"/{pokemon['type2'].title()}" if pd.notna(pokemon.get('type2')) else ""
        pokemon_list.append({
            'Name': pokemon['name'].title(),
            'BST': int(pokemon['base_stat_total']),
            'Type': f"{pokemon['type1'].title()}{type2_str}"
        })
    
    # Display as a compact dataframe
    if pokemon_list:
        df_display = pd.DataFrame(pokemon_list)
        st.sidebar.dataframe(
            df_display,
            use_container_width=True,
            hide_index=True,
            height=min(300, len(pokemon_list) * 35 + 40)  # Dynamic height
        )


def display_pokemon_sidebar(pokemon_data, pokemon_df_row):
    """Display detailed Pokemon information in sidebar"""
    """Display detailed Pokemon information in sidebar"""
    if pokemon_data:
        st.sidebar.markdown(f'<h1 style="color: white;">{pokemon_data.get("name", "Unknown").title()}</h1>', unsafe_allow_html=True)
        
        # Sprites first
        sprites = pokemon_data.get('sprites', {})
        if sprites:
            st.sidebar.markdown('<h3 style="color: white;">Sprites</h3>', unsafe_allow_html=True)
            col1, col2 = st.sidebar.columns(2)
            
            front_default = sprites.get('front_default')
            if front_default:
                col1.image(front_default, caption="Front", width=100)
            
            back_default = sprites.get('back_default')
            if back_default:
                col2.image(back_default, caption="Back", width=100)
        
        # Basic info
        st.sidebar.markdown('<h3 style="color: white;">Basic Information</h3>', unsafe_allow_html=True)
        height_dm = pokemon_data.get('height', 0)
        weight_hg = pokemon_data.get('weight', 0)
        st.sidebar.markdown(f'<p style="color: white;"><strong>Height:</strong> {height_dm/10:.1f} m</p>', unsafe_allow_html=True)
        st.sidebar.markdown(f'<p style="color: white;"><strong>Weight:</strong> {weight_hg/10:.1f} kg</p>', unsafe_allow_html=True)
        
        # Types
        types = pokemon_data.get('types', [])
        if types:
            type_str = " / ".join([t.get('type', {}).get('name', '').title() for t in types])
            st.sidebar.markdown(f'<p style="color: white;"><strong>Type:</strong> {type_str}</p>', unsafe_allow_html=True)
        
        # Stats from our dataset
        st.sidebar.markdown('<h3 style="color: white;">Base Stats</h3>', unsafe_allow_html=True)
        stats = {
            'HP': pokemon_df_row['hp'],
            'Attack': pokemon_df_row['attack'],
            'Defense': pokemon_df_row['defense'],
            'Sp. Attack': pokemon_df_row['sp_attack'],
            'Sp. Defense': pokemon_df_row['sp_defense'],
            'Speed': pokemon_df_row['speed'],
            'Total': pokemon_df_row['base_stat_total']
        }
        
        for stat_name, stat_value in stats.items():
            st.sidebar.metric(stat_name, int(stat_value))
        
        # Abilities
        abilities = pokemon_data.get('abilities', [])
        if abilities:
            st.sidebar.markdown('<h3 style="color: white;">Abilities</h3>', unsafe_allow_html=True)
            for ability in abilities:
                ability_name = ability.get('ability', {}).get('name', '').replace('-', ' ').title()
                is_hidden = ability.get('is_hidden', False)
                hidden_text = " (Hidden)" if is_hidden else ""
                st.sidebar.markdown(f'<p style="color: white;">• {ability_name}{hidden_text}</p>', unsafe_allow_html=True)
    else:
        st.sidebar.error("Could not load Pokemon details")




def create_bar_chart(pokemon_df):
    """Create standalone bar chart for type distribution"""
    # Count both type1 and type2 occurrences
    type1_counts = pokemon_df['type1'].value_counts()
    type2_counts = pokemon_df['type2'].value_counts()
    
    # Combine the counts (some types might appear in both type1 and type2)
    all_types = set(type1_counts.index) | set(type2_counts.index)
    type_counts = {}
    for type_name in all_types:
        count1 = type1_counts.get(type_name, 0)
        count2 = type2_counts.get(type_name, 0)
        type_counts[type_name] = count1 + count2
    
    # Sort by count descending
    sorted_types = sorted(type_counts.items(), key=lambda x: x[1], reverse=True)
    type_names = [item[0] for item in sorted_types]
    type_values = [item[1] for item in sorted_types]
    
    fig = go.Figure(data=[go.Bar(
        x=type_names,
        y=type_values,
        hovertemplate='<b>%{x}</b><br>Count: %{y}<extra></extra>',
        marker=dict(color='lightblue', line=dict(color='darkblue', width=1))
    )])
    
    fig.update_layout(
        title="Type Distribution",
        xaxis_title="Pokemon Type",
        yaxis_title="Count",
        height=400,
        xaxis=dict(tickangle=45)
    )
    return fig

def create_histogram_chart(pokemon_df):
    """Create standalone histogram for BST distribution"""
    fig = go.Figure(data=[go.Histogram(
        x=pokemon_df['base_stat_total'],
        nbinsx=20,
        hovertemplate='BST: %{x}<br>Count: %{y}<extra></extra>'
    )])
    
    fig.update_layout(
        title="Base Stat Total Distribution",
        xaxis_title="Base Stat Total",
        yaxis_title="Count",
        height=400
    )
    return fig


def create_scatter_charts(pokemon_df, defense_x_axis='defense', defense_y_axis='hp', speed_x_axis='speed', speed_y_axis='attack'):
    """Create the bottom row dynamic scatter charts"""
    from plotly.subplots import make_subplots
    
    fig = make_subplots(
        rows=1, cols=2,
        subplot_titles=(
            f'{defense_x_axis.replace("_", " ").title()} vs {defense_y_axis.replace("_", " ").title()}', 
            f'{speed_x_axis.replace("_", " ").title()} vs {speed_y_axis.replace("_", " ").title()}'
        ),
        specs=[[{"type": "scatter"}, {"type": "scatter"}]]
    )
    
    # Left scatter plot
    fig.add_trace(
        go.Scatter(
            x=pokemon_df[defense_x_axis],
            y=pokemon_df[defense_y_axis],
            mode='markers',
            text=pokemon_df['name'].str.title(),
            customdata=pokemon_df.index,
            name=f"{defense_x_axis.replace('_', ' ').title()} vs {defense_y_axis.replace('_', ' ').title()}",
            hovertemplate=f'<b>%{{text}}</b><br>{defense_x_axis.replace("_", " ").title()}: %{{x}}<br>{defense_y_axis.replace("_", " ").title()}: %{{y}}<extra></extra>',
            marker=dict(size=8, opacity=0.7, color='blue')
        ),
        row=1, col=1
    )
    
    # Right scatter plot
    fig.add_trace(
        go.Scatter(
            x=pokemon_df[speed_x_axis],
            y=pokemon_df[speed_y_axis],
            mode='markers',
            text=pokemon_df['name'].str.title(),
            customdata=pokemon_df.index,
            name=f"{speed_x_axis.replace('_', ' ').title()} vs {speed_y_axis.replace('_', ' ').title()}",
            hovertemplate=f'<b>%{{text}}</b><br>{speed_x_axis.replace("_", " ").title()}: %{{x}}<br>{speed_y_axis.replace("_", " ").title()}: %{{y}}<extra></extra>',
            marker=dict(size=8, opacity=0.7, color='red')
        ),
        row=1, col=2
    )
    
    fig.update_layout(height=400, showlegend=False)
    return fig


def create_pokemon_distribution_chart(pokemon_df, defense_x_axis='defense', defense_y_axis='hp', speed_x_axis='speed', speed_y_axis='attack'):
    """Create basic distribution charts with click functionality and dynamic axes"""
    from plotly.subplots import make_subplots
    
    # Create subplots
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=('Type Distribution', 'Base Stat Total Distribution', 
                       f'{defense_x_axis.replace("_", " ").title()} vs {defense_y_axis.replace("_", " ").title()}', 
                       f'{speed_x_axis.replace("_", " ").title()} vs {speed_y_axis.replace("_", " ").title()}'),
        specs=[[{"type": "pie"}, {"type": "histogram"}],
               [{"type": "scatter"}, {"type": "scatter"}]]
    )
    
    # Type distribution (pie chart)
    type_counts = pokemon_df['type1'].value_counts()
    fig.add_trace(
        go.Pie(
            labels=type_counts.index,
            values=type_counts.values,
            name="Type Distribution",
            hovertemplate='<b>%{label}</b><br>Count: %{value}<br>Percentage: %{percent}<extra></extra>'
        ),
        row=1, col=1
    )
    
    # BST distribution (histogram)
    fig.add_trace(
        go.Histogram(
            x=pokemon_df['base_stat_total'],
            nbinsx=20,
            name="BST Distribution",
            hovertemplate='BST: %{x}<br>Count: %{y}<extra></extra>'
        ),
        row=1, col=2
    )
    
    # Dynamic Defense scatter (clickable)
    fig.add_trace(
        go.Scatter(
            x=pokemon_df[defense_x_axis],
            y=pokemon_df[defense_y_axis],
            mode='markers',
            text=pokemon_df['name'].str.title(),
            customdata=pokemon_df.index,
            name=f"{defense_x_axis.replace('_', ' ').title()} vs {defense_y_axis.replace('_', ' ').title()}",
            hovertemplate=f'<b>%{{text}}</b><br>{defense_x_axis.replace("_", " ").title()}: %{{x}}<br>{defense_y_axis.replace("_", " ").title()}: %{{y}}<extra></extra>',
            marker=dict(size=8, opacity=0.7, color='blue')
        ),
        row=2, col=1
    )
    
    # Dynamic Speed scatter (clickable)
    fig.add_trace(
        go.Scatter(
            x=pokemon_df[speed_x_axis],
            y=pokemon_df[speed_y_axis],
            mode='markers',
            text=pokemon_df['name'].str.title(),
            customdata=pokemon_df.index,
            name=f"{speed_x_axis.replace('_', ' ').title()} vs {speed_y_axis.replace('_', ' ').title()}",
            hovertemplate=f'<b>%{{text}}</b><br>{speed_x_axis.replace("_", " ").title()}: %{{x}}<br>{speed_y_axis.replace("_", " ").title()}: %{{y}}<extra></extra>',
            marker=dict(size=8, opacity=0.7, color='red')
        ),
        row=2, col=2
    )
    
    fig.update_layout(height=800, showlegend=False)
    return fig


def render_data_overview(pokemon_df, abilities_df, moves_df):
    """Render the minimal data overview page with clickable charts"""
    st.title("Pokemon Data Overview")
    
    # Basic metrics
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Pokemon", len(pokemon_df))
    with col2:
        st.metric("Total Abilities", len(abilities_df))
    with col3:
        st.metric("Average BST", f"{pokemon_df['base_stat_total'].mean():.0f}")
    
    # Available stat columns
    stat_columns = ['hp', 'attack', 'defense', 'sp_attack', 'sp_defense', 'speed', 'base_stat_total']
    stat_labels = ['HP', 'Attack', 'Defense', 'Sp. Attack', 'Sp. Defense', 'Speed', 'Base Stat Total']
    stat_options = dict(zip(stat_columns, stat_labels))
    
    # First row - Type and BST charts displayed side by side
    col1, col2 = st.columns(2)
    
    with col1:
        bar_chart = create_bar_chart(pokemon_df)
        bar_event = st.plotly_chart(bar_chart, use_container_width=True, on_select="rerun", key="bar_chart")
    
    with col2:
        histogram_chart = create_histogram_chart(pokemon_df)
        histogram_event = st.plotly_chart(histogram_chart, use_container_width=True, on_select="rerun", key="histogram_chart")
    
    # Second row - Dynamic scatter plots with controls above each
    col1, col2 = st.columns(2)
    
    with col1:
        subcol1, subcol2 = st.columns(2)
        with subcol1:
            defense_x = st.selectbox(
                "X-axis:",
                options=stat_columns,
                index=2,  # defense
                format_func=lambda x: stat_options[x],
                key='defense_x'
            )
        with subcol2:
            defense_y = st.selectbox(
                "Y-axis:",
                options=stat_columns,
                index=0,  # hp
                format_func=lambda x: stat_options[x],
                key='defense_y'
            )
    
    with col2:
        subcol3, subcol4 = st.columns(2)
        with subcol3:
            speed_x = st.selectbox(
                "X-axis:",
                options=stat_columns,
                index=5,  # speed
                format_func=lambda x: stat_options[x],
                key='speed_x'
            )
        with subcol4:
            speed_y = st.selectbox(
                "Y-axis:",
                options=stat_columns,
                index=1,  # attack
                format_func=lambda x: stat_options[x],
                key='speed_y'
            )
    
    # Dynamic scatter plots
    scatter_fig = create_scatter_charts(
        pokemon_df, 
        defense_x_axis=defense_x, 
        defense_y_axis=defense_y,
        speed_x_axis=speed_x, 
        speed_y_axis=speed_y
    )
    scatter_chart_event = st.plotly_chart(scatter_fig, use_container_width=True, on_select="rerun", key="scatter_chart")
    
    # Handle chart clicks - bar chart shows popup, scatter chart shows sidebar
    selected_pokemon = None
    selected_type = None
    selected_bst_range = None
    
    # Check for bar chart clicks - show in popup
    if bar_event and bar_event.selection and bar_event.selection.points:
        point = bar_event.selection.points[0]
        if 'x' in point:
            selected_type = point['x']
    
    # Check for histogram chart clicks - show in popup
    if histogram_event and histogram_event.selection and histogram_event.selection.points:
        point = histogram_event.selection.points[0]
        if 'x' in point:
            selected_bst_range = point['x']
    
    # Check for scatter chart clicks - show in sidebar
    if scatter_chart_event and scatter_chart_event.selection and scatter_chart_event.selection.points:
        point = scatter_chart_event.selection.points[0]
        if 'customdata' in point and point['customdata'] is not None:
            pokemon_index = point['customdata']
            pokemon_row = pokemon_df.iloc[pokemon_index]
            selected_pokemon = pokemon_row['name']
    
    # Show type details in popup if bar chart was clicked
    if selected_type:
        @st.dialog(f"{selected_type.title()} Type Pokemon")
        def show_type_popup():
            # Get Pokemon of this type (check both type1 and type2)
            type_pokemon = pokemon_df[
                (pokemon_df['type1'] == selected_type) | 
                (pokemon_df['type2'] == selected_type)
            ]
            
            # Type summary stats in columns
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Count", len(type_pokemon))
            with col2:
                st.metric("Average BST", f"{type_pokemon['base_stat_total'].mean():.0f}")
            with col3:
                st.metric("Strongest", type_pokemon['base_stat_total'].max())
            
            st.divider()
            
            # All Pokemon of this type (sorted by BST descending)
            st.subheader("All Pokemon")
            all_pokemon = type_pokemon.sort_values('base_stat_total', ascending=False)[['name', 'base_stat_total', 'type1', 'type2']]
            all_pokemon_display = all_pokemon.copy()
            all_pokemon_display['name'] = all_pokemon_display['name'].str.title()
            all_pokemon_display['type1'] = all_pokemon_display['type1'].str.title()
            all_pokemon_display['type2'] = all_pokemon_display['type2'].fillna('').str.title()
            all_pokemon_display.columns = ['Name', 'BST', 'Type 1', 'Type 2']
            st.dataframe(all_pokemon_display, use_container_width=True, hide_index=True, height=400)
        
        show_type_popup()
    
    # Show BST range details in popup if histogram was clicked
    if selected_bst_range:
        @st.dialog(f"Pokemon with BST around {int(selected_bst_range)}")
        def show_bst_popup():
            # Define BST range (±25 from clicked value for a reasonable range)
            bst_center = selected_bst_range
            bst_min = bst_center - 25
            bst_max = bst_center + 25
            
            # Get Pokemon in this BST range
            bst_pokemon = pokemon_df[
                (pokemon_df['base_stat_total'] >= bst_min) & 
                (pokemon_df['base_stat_total'] <= bst_max)
            ]
            
            # BST range summary stats in columns
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Count", len(bst_pokemon))
            with col2:
                st.metric("BST Range", f"{int(bst_min)}-{int(bst_max)}")
            with col3:
                if len(bst_pokemon) > 0:
                    st.metric("Average BST", f"{bst_pokemon['base_stat_total'].mean():.0f}")
                else:
                    st.metric("Average BST", "N/A")
            
            st.divider()
            
            # All Pokemon in this BST range (sorted by BST descending)
            if len(bst_pokemon) > 0:
                st.subheader("All Pokemon in Range")
                all_pokemon = bst_pokemon.sort_values('base_stat_total', ascending=False)[['name', 'base_stat_total', 'type1', 'type2']]
                all_pokemon_display = all_pokemon.copy()
                all_pokemon_display['name'] = all_pokemon_display['name'].str.title()
                all_pokemon_display['type1'] = all_pokemon_display['type1'].str.title()
                all_pokemon_display['type2'] = all_pokemon_display['type2'].fillna('').str.title()
                all_pokemon_display.columns = ['Name', 'BST', 'Type 1', 'Type 2']
                st.dataframe(all_pokemon_display, use_container_width=True, hide_index=True, height=400)
            else:
                st.info("No Pokemon found in this BST range.")
        
        show_bst_popup()
    
    # Show individual Pokemon details in sidebar if scatter chart was clicked
    if selected_pokemon:
        pokemon_row = pokemon_df[pokemon_df['name'] == selected_pokemon].iloc[0]
        pokemon_details = fetch_pokemon_details(selected_pokemon)
        display_pokemon_sidebar(pokemon_details, pokemon_row)
