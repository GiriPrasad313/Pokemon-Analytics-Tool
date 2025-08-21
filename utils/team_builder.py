"""
Team Builder Page
Interactive team building with analysis and recommendations
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import sys
import os

# Add the project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

from src.team_builder.core.team_analyzer import TeamAnalyzer


def render_team_builder(pokemon_df):
    """Render the team builder page"""
    # Team selection interface
    st.subheader("Build Your Team")
    
    # Create team analyzer
    analyzer = TeamAnalyzer()
    
    # Pokémon selection
    available_pokemon = pokemon_df[['id', 'name', 'type1', 'type2', 'base_stat_total']].copy()
    available_pokemon['display_name'] = available_pokemon.apply(
        lambda x: f"{x['name'].title()} ({x['type1']}" + 
                 (f"/{x['type2']}" if pd.notna(x['type2']) else "") + 
                 f") - BST: {x['base_stat_total']}", axis=1
    )
    
    # Initialize persistent state for team selection
    if 'selected_pokemon' not in st.session_state:
        st.session_state.selected_pokemon = []
    
    # Callback function to update persistent state
    def update_team_selection():
        st.session_state.selected_pokemon = st.session_state.pokemon_selector
    
    selected_pokemon = st.multiselect(
        "Select up to 6 Pokémon for your team:",
        options=available_pokemon['id'].tolist(),
        format_func=lambda x: available_pokemon[available_pokemon['id'] == x]['display_name'].iloc[0],
        max_selections=6,
        key='pokemon_selector',
        default=st.session_state.selected_pokemon,
        on_change=update_team_selection
    )
    
    if selected_pokemon:
        # Analyze team
        try:
            team_analysis = analyzer.analyze_team(selected_pokemon)
            
            # Display team
            st.subheader("Your Team")
            team_names = ", ".join(team_analysis['team_names'])
            st.write(f"**Team:** {team_names}")
            
            # Team metrics
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Team Score", f"{team_analysis['team_score']}/100")
            with col2:
                st.metric("Average BST", f"{team_analysis['stats']['avg_bst']:.0f}")
            with col3:
                st.metric("Coverage Gaps", len(team_analysis['coverage_gaps']))
            with col4:
                st.metric("Major Threats", len(team_analysis['major_threats']))
            
            # Coverage analysis
            st.subheader("Type Coverage Analysis")
            
            coverage_data = pd.DataFrame(list(team_analysis['coverage'].items()), 
                                       columns=['Type', 'Effectiveness'])
            coverage_data['Status'] = coverage_data['Effectiveness'].apply(
                lambda x: 'Super Effective' if x >= 2.0 else 'Effective' if x > 1.0 else 'Weak Coverage'
            )
            
            coverage_fig = px.bar(
                coverage_data, 
                x='Type', 
                y='Effectiveness',
                color='Status',
                title='Offensive Type Coverage',
                color_discrete_map={
                    'Super Effective': '#2ecc71',
                    'Effective': '#f39c12', 
                    'Weak Coverage': '#e74c3c'
                }
            )
            st.plotly_chart(coverage_fig, use_container_width=True)
            
            # Move Coverage Details
            st.subheader("Recommended Movesets for Maximum Coverage")
            with st.expander("View suggested 4-move sets for optimal type coverage", expanded=False):
                # Create a dropdown to select which Pokemon's moves to display
                pokemon_options = list(team_analysis['best_movesets'].keys())
                selected_pokemon_for_moves = st.selectbox(
                    "Select a Pokémon to view its recommended moveset:",
                    options=pokemon_options,
                    key="pokemon_moves_selector"
                )
                
                if selected_pokemon_for_moves:
                    best_moves = team_analysis['best_movesets'][selected_pokemon_for_moves]
                    st.markdown(f"**<span style='color: white; font-size: 18px;'>{selected_pokemon_for_moves.title()} - Recommended Moveset:</span>**", unsafe_allow_html=True)
                    
                    # Check if we have moves to display
                    if best_moves:
                        # Display recommended moves with new format
                        for i, move in enumerate(best_moves, 1):
                            # Get move power display
                            power = move.get('power', 0)
                            if power and power > 0:
                                power_display = f"{power} power"
                                move_class = "damaging"
                            else:
                                power_display = "Status move"
                                move_class = "status"
                            
                            # Get move score for quality indicator
                            score = move.get('final_score', move.get('base_score', 0))
                            
                            # Color coding based on score
                            if score >= 20:
                                name_color = "#4CAF50"  # Green for excellent
                            elif score >= 0:
                                name_color = "#81C784"  # Light green for good
                            elif score >= -20:
                                name_color = "#FFC107"  # Yellow for acceptable
                            else:
                                name_color = "#FF9800"  # Orange for suboptimal
                            
                            # Calculate type effectiveness for coverage info
                            move_type = move.get('type', 'normal')
                            all_types = ['normal', 'fire', 'water', 'electric', 'grass', 'ice',
                                       'fighting', 'poison', 'ground', 'flying', 'psychic',
                                       'bug', 'rock', 'ghost', 'dragon']
                            
                            # Create coverage text by checking effectiveness
                            super_effective_types = []
                            for target_type in all_types:
                                # Simple type chart lookup
                                effectiveness = analyzer.calculate_damage_multiplier(move_type, [target_type])
                                if effectiveness >= 2.0:
                                    super_effective_types.append(target_type.title())
                            
                            if super_effective_types:
                                coverage_text = f"Super effective vs: {', '.join(super_effective_types)}"
                                coverage_count = len(super_effective_types)
                            else:
                                coverage_text = "Neutral/status coverage"
                                coverage_count = 0
                            
                            st.markdown(
                                f"<span style='color: white; margin-left: 20px;'>"
                                f"**{i}. <span style='color: {name_color};'>{move['name']}</span>** "
                                f"({move_type.title()} - {power_display})<br>"
                                f"<span style='margin-left: 30px; color: #B0BEC5; font-size: 14px;'>{coverage_text}"
                                f"{f' ({coverage_count} types)' if coverage_count > 0 else ''}"
                                f" | Quality Score: {score:.0f}</span>"
                                f"</span><br>", 
                                unsafe_allow_html=True
                            )
                        
                        st.markdown("<br>", unsafe_allow_html=True)  # Add spacing
                    else:
                        st.markdown("<span style='color: #ff6b6b; margin-left: 20px;'>No moves found for this Pokémon.</span>", unsafe_allow_html=True)
            
            # Threats and recommendations
            if team_analysis['major_threats']:
                st.subheader("Major Threats (by Type)")
                threats_df = pd.DataFrame([
                    {'Type': threat_type, 'Affected Pokémon': ', '.join(pokemon_list)}
                    for threat_type, pokemon_list in team_analysis['major_threats'].items()
                ])
                st.dataframe(threats_df, hide_index=True)
            
            # Specific Pokemon threats
            if team_analysis['specific_threats']:
                st.subheader("Specific Pokémon Threats")
                
                # Get threat Pokemon data for filtering
                threat_pokemon_data = {}
                for threat_name in team_analysis['specific_threats'].keys():
                    threat_info = pokemon_df[pokemon_df['name'].str.lower() == threat_name.lower()]
                    if not threat_info.empty:
                        threat_row = threat_info.iloc[0]
                        threat_types = [threat_row['type1']]
                        if pd.notna(threat_row['type2']):
                            threat_types.append(threat_row['type2'])
                        threat_pokemon_data[threat_name] = threat_types
                
                # Create type filter dropdown
                all_threat_types = set()
                for types in threat_pokemon_data.values():
                    all_threat_types.update(types)
                all_threat_types = sorted(list(all_threat_types))
                
                selected_threat_type = st.selectbox(
                    "Filter threats by type:",
                    options=['All Types'] + all_threat_types,
                    key="threat_type_filter"
                )
                
                # Filter threats based on selected type
                filtered_threats = {}
                for threat_name, threatened_members in team_analysis['specific_threats'].items():
                    if selected_threat_type == 'All Types':
                        filtered_threats[threat_name] = threatened_members
                    elif threat_name in threat_pokemon_data:
                        threat_types = threat_pokemon_data[threat_name]
                        if selected_threat_type in threat_types:
                            filtered_threats[threat_name] = threatened_members
                
                # Display filtered threats
                if filtered_threats:
                    for threat_name, threatened_members in filtered_threats.items():
                        # Get threat type info for display
                        threat_type_display = ""
                        if threat_name in threat_pokemon_data:
                            types = threat_pokemon_data[threat_name]
                            threat_type_display = f" ({'/'.join(types)})"
                        
                        with st.expander(f"**{threat_name.title()}{threat_type_display}** threatens {len(threatened_members)} team members"):
                            for threat in threatened_members:
                                st.markdown(
                                    f"<span style='color: white; margin-left: 10px;'>• **{threat['pokemon']}** vulnerable to "
                                    f"<span style='color: #ff6b6b; font-weight: bold;'>{threat['move_name']}</span> "
                                    f"({threat['move_type']} - {threat['effectiveness']:.1f}x damage)</span>", 
                                    unsafe_allow_html=True
                                )
                            st.markdown("<br>", unsafe_allow_html=True)
                else:
                    st.write(f"No {selected_threat_type} type threats found.")
            
            if team_analysis['coverage_gaps']:
                st.subheader("Coverage Recommendations")
                gaps_df = pd.DataFrame([
                    {'Type': gap_type, 'Current Effectiveness': f"{effectiveness:.1f}x"}
                    for gap_type, effectiveness in team_analysis['coverage_gaps'].items()
                ])
                st.dataframe(gaps_df, hide_index=True)
                
                # Show specific move suggestions
                if team_analysis['coverage_suggestions']:
                    st.subheader("Specific Move Suggestions")
                    for gap_type, suggestions in team_analysis['coverage_suggestions'].items():
                        st.markdown(f"**<span style='color: #4CAF50; font-size: 16px;'>To cover {gap_type.title()} types:</span>**", unsafe_allow_html=True)
                        for suggestion in suggestions:
                            pokemon_name = suggestion['pokemon']
                            moves = suggestion['moves']
                            move_text = ", ".join([f"<span style='color: #81C784;'>{move['name']}</span> ({move['type']} - {move['power']} power)" for move in moves])
                            st.markdown(f"<span style='color: white; margin-left: 15px;'>• **{pokemon_name}** can learn: {move_text}</span>", unsafe_allow_html=True)
                        st.markdown("<br>", unsafe_allow_html=True)
                
                st.write("Consider teaching your Pokémon moves that are super effective against these types, or add Pokémon that can learn such moves.")
            
            # Pokemon Recommendations (for incomplete teams)
            if 'pokemon_recommendations' in team_analysis and team_analysis['pokemon_recommendations']:
                recommendations_data = team_analysis['pokemon_recommendations']
                
                # Check if there's an error or if we have recommendations
                if 'error' in recommendations_data:
                    if recommendations_data.get('recommendations'):  # Error but still has recommendations
                        st.warning(f"Recommendation warning: {recommendations_data['error']}")
                    else:  # Error with no recommendations
                        st.error(f"Could not generate recommendations: {recommendations_data['error']}")
                        
                if recommendations_data.get('recommendations'):
                    st.subheader("Recommended Pokemon")
                    
                    # Add search functionality
                    all_recommendations = recommendations_data['recommendations']
                    
                    # Create searchable dropdown for Pokemon - include ALL Pokemon, not just recommendations
                    all_pokemon_names = pokemon_df['name'].tolist()
                    search_pokemon = st.selectbox(
                        "Search for ANY Pokemon to see its recommendation score:",
                        options=[''] + all_pokemon_names,
                        format_func=lambda x: "Select a Pokemon..." if x == '' else x.title(),
                        key="pokemon_search"
                    )
                    
                    if search_pokemon:
                        # Find exact matching Pokemon from all recommendations
                        matching_recs = [rec for rec in all_recommendations 
                                       if rec['name'].lower() == search_pokemon.lower()]
                        
                        if matching_recs:
                            st.markdown("**Search Results:**")
                            for rec in matching_recs:  # Show exact match
                                with st.expander(
                                    f"**{rec['name'].title()}** ({'/'.join(rec['types'])}) - Recommendation Score: {rec['recommendation_score']:.1f}/100",
                                    expanded=True
                                ):
                                    # Create columns for pokemon info
                                    info_col, stats_col = st.columns([2, 1])
                                    
                                    with info_col:
                                        # Display reasons
                                        st.markdown("**<span style='color: white;'>Why this Pokemon?</span>**", unsafe_allow_html=True)
                                        for reason in rec['reasons']:
                                            st.markdown(f"<span style='color: white;'>• {reason}</span>", unsafe_allow_html=True)
                                        
                                        # Add button to add to team (if there's space)
                                        if len(selected_pokemon) < 6:
                                            if st.button(f"Add {rec['name'].title()} to Team", key=f"search_add_{rec['id']}"):
                                                if rec['id'] not in selected_pokemon:
                                                    new_team = selected_pokemon + [rec['id']]
                                                    st.session_state.selected_pokemon = new_team
                                                    st.rerun()
                                                else:
                                                    st.warning(f"{rec['name'].title()} is already on your team!")
                                    
                                    with stats_col:
                                        st.markdown("**<span style='color: white;'>Stats</span>**", unsafe_allow_html=True)
                                        st.markdown(f"<span style='color: white;'>BST: {rec['base_stat_total']}</span>", unsafe_allow_html=True)
                                        st.markdown(f"<span style='color: white;'>Types: {'/'.join(rec['types'])}</span>", unsafe_allow_html=True)
                                        st.markdown(f"<span style='color: white;'>Score: {rec['recommendation_score']:.1f}</span>", unsafe_allow_html=True)
                        else:
                            # Pokemon not in recommendations - calculate its score manually
                            st.markdown("**Search Results:**")
                            try:
                                # Get the Pokemon's ID from the dataframe
                                pokemon_info = pokemon_df[pokemon_df['name'].str.lower() == search_pokemon.lower()]
                                if not pokemon_info.empty:
                                    pokemon_id = pokemon_info.iloc[0]['id']
                                    # Calculate recommendation score for this specific Pokemon
                                    score_result = analyzer.get_pokemon_recommendation_score(selected_pokemon, pokemon_id)
                                    
                                    if score_result and 'recommendation_score' in score_result:
                                        with st.expander(
                                            f"**{search_pokemon.title()}** ({'/'.join(score_result.get('types', []))}) - Recommendation Score: {score_result['recommendation_score']:.1f}/100",
                                            expanded=True
                                        ):
                                            # Create columns for pokemon info
                                            info_col, stats_col = st.columns([2, 1])
                                            
                                            with info_col:
                                                # Display reasons
                                                st.markdown("**<span style='color: white;'>Why this Pokemon?</span>**", unsafe_allow_html=True)
                                                for reason in score_result.get('reasons', []):
                                                    st.markdown(f"<span style='color: white;'>• {reason}</span>", unsafe_allow_html=True)
                                                
                                                # Add button to add to team (if there's space)
                                                if len(selected_pokemon) < 6:
                                                    if st.button(f"Add {search_pokemon.title()} to Team", key=f"search_add_{pokemon_id}"):
                                                        if pokemon_id not in selected_pokemon:
                                                            new_team = selected_pokemon + [pokemon_id]
                                                            st.session_state.selected_pokemon = new_team
                                                            st.rerun()
                                                        else:
                                                            st.warning(f"{search_pokemon.title()} is already on your team!")
                                            
                                            with stats_col:
                                                st.markdown("**<span style='color: white;'>Stats</span>**", unsafe_allow_html=True)
                                                st.markdown(f"<span style='color: white;'>BST: {score_result.get('base_stat_total', 'N/A')}</span>", unsafe_allow_html=True)
                                                st.markdown(f"<span style='color: white;'>Types: {'/'.join(score_result.get('types', []))}</span>", unsafe_allow_html=True)
                                                st.markdown(f"<span style='color: white;'>Recommendation Score: {score_result['recommendation_score']:.1f}</span>", unsafe_allow_html=True)
                                    else:
                                        st.error(f"Could not calculate recommendation score for {search_pokemon.title()}")
                                else:
                                    st.error(f"Pokemon {search_pokemon.title()} not found in database")
                            except Exception as e:
                                st.error(f"Error calculating score for {search_pokemon.title()}: {str(e)}")
                        st.markdown("---")
                    
                    # Display top 10 recommendations
                    st.markdown("**Top Recommendations:**")
                    recommendations = recommendations_data['recommendations']
                    top_recommendations = recommendations[:10]  # Always show top 10
                    
                    if top_recommendations:
                        # Display recommendations in cards
                        for i, rec in enumerate(top_recommendations, 1):
                            with st.expander(
                                f"{i}. **{rec['name'].title()}** ({'/'.join(rec['types'])}) - Recommendation Score: {rec['recommendation_score']:.1f}/100",
                                expanded=False  # All collapsed initially
                            ):
                                # Create columns for pokemon info
                                info_col, stats_col = st.columns([2, 1])
                                
                                with info_col:
                                    # Display reasons
                                    st.markdown("**<span style='color: white;'>Why this Pokemon?</span>**", unsafe_allow_html=True)
                                    for reason in rec['reasons']:
                                        st.markdown(f"<span style='color: white;'>• {reason}</span>", unsafe_allow_html=True)
                                    
                                    # Add button to add to team (if there's space)
                                    if len(selected_pokemon) < 6:
                                        if st.button(f"Add {rec['name'].title()} to Team", key=f"add_{rec['id']}"):
                                            if rec['id'] not in selected_pokemon:
                                                new_team = selected_pokemon + [rec['id']]
                                                st.session_state.selected_pokemon = new_team
                                                st.rerun()
                                            else:
                                                st.warning(f"{rec['name'].title()} is already on your team!")
                                
                                with stats_col:
                                    st.markdown("**<span style='color: white;'>Stats</span>**", unsafe_allow_html=True)
                                    st.markdown(f"<span style='color: white;'>BST: {rec['base_stat_total']}</span>", unsafe_allow_html=True)
                                    st.markdown(f"<span style='color: white;'>Types: {'/'.join(rec['types'])}</span>", unsafe_allow_html=True)
                                    st.markdown(f"<span style='color: white;'>Recommendation Score: {rec['recommendation_score']:.1f}</span>", unsafe_allow_html=True)
                    else:
                        st.info("No recommendations available at this time.")
                elif len(selected_pokemon) < 6:
                    st.info("Add 3+ Pokemon to your team to see recommendations for completing it!")
            elif len(selected_pokemon) >= 3 and len(selected_pokemon) < 6:
                # Show loading state or try to get recommendations manually
                with st.spinner("Generating Pokemon recommendations..."):
                    try:
                        recs_only = analyzer.get_team_recommendations_only(selected_pokemon)
                        if recs_only.get('recommendations'):
                            st.subheader("Recommended Pokemon")
                            
                            all_recommendations = recs_only['recommendations']
                            
                            # Create searchable dropdown for Pokemon - include ALL Pokemon
                            all_pokemon_names_manual = pokemon_df['name'].tolist()
                            search_pokemon_manual = st.selectbox(
                                "Search for ANY Pokemon to see its recommendation score:",
                                options=[''] + all_pokemon_names_manual,
                                format_func=lambda x: "Select a Pokemon..." if x == '' else x.title(),
                                key="pokemon_search_manual"
                            )
                            
                            if search_pokemon_manual:
                                # Find exact matching Pokemon
                                matching_recs = [rec for rec in all_recommendations 
                                               if rec['name'].lower() == search_pokemon_manual.lower()]
                                
                                if matching_recs:
                                    st.markdown("**Search Results:**")
                                    for rec in matching_recs:  # Show exact match
                                        with st.expander(f"**{rec['name'].title()}** - Recommendation Score: {rec['recommendation_score']:.1f}/100", expanded=True):
                                            for reason in rec['reasons']:
                                                st.markdown(f"• {reason}")
                                            
                                            if len(selected_pokemon) < 6:
                                                if st.button(f"Add {rec['name'].title()} to Team", key=f"manual_search_add_{rec['id']}"):
                                                    if rec['id'] not in selected_pokemon:
                                                        new_team = selected_pokemon + [rec['id']]
                                                        st.session_state.selected_pokemon = new_team
                                                        st.rerun()
                                else:
                                    # Pokemon not in recommendations - calculate its score manually
                                    st.markdown("**Search Results:**")
                                    try:
                                        # Get the Pokemon's ID from the dataframe
                                        pokemon_info = pokemon_df[pokemon_df['name'].str.lower() == search_pokemon_manual.lower()]
                                        if not pokemon_info.empty:
                                            pokemon_id = pokemon_info.iloc[0]['id']
                                            # Calculate recommendation score for this specific Pokemon
                                            score_result = analyzer.get_pokemon_recommendation_score(selected_pokemon, pokemon_id)
                                            
                                            if score_result and 'recommendation_score' in score_result:
                                                with st.expander(f"**{search_pokemon_manual.title()}** - Recommendation Score: {score_result['recommendation_score']:.1f}/100", expanded=True):
                                                    for reason in score_result.get('reasons', []):
                                                        st.markdown(f"• {reason}")
                                                    
                                                    if len(selected_pokemon) < 6:
                                                        if st.button(f"Add {search_pokemon_manual.title()} to Team", key=f"manual_search_add_{pokemon_id}"):
                                                            if pokemon_id not in selected_pokemon:
                                                                new_team = selected_pokemon + [pokemon_id]
                                                                st.session_state.selected_pokemon = new_team
                                                                st.rerun()
                                            else:
                                                st.error(f"Could not calculate recommendation score for {search_pokemon_manual.title()}")
                                        else:
                                            st.error(f"Pokemon {search_pokemon_manual.title()} not found in database")
                                    except Exception as e:
                                        st.error(f"Error calculating score for {search_pokemon_manual.title()}: {str(e)}")
                                st.markdown("---")
                            
                            # Simple display for manually fetched recommendations - show top 10
                            st.markdown("**Top Recommendations:**")
                            recommendations = recs_only['recommendations'][:10]  # Show top 10
                            
                            for i, rec in enumerate(recommendations, 1):
                                with st.expander(f"{i}. **{rec['name'].title()}** - Recommendation Score: {rec['recommendation_score']:.1f}", expanded=False):
                                    for reason in rec['reasons']:
                                        st.markdown(f"• {reason}")
                                    
                                    if len(selected_pokemon) < 6:
                                        if st.button(f"Add {rec['name'].title()} to Team", key=f"manual_add_{rec['id']}"):
                                            if rec['id'] not in selected_pokemon:
                                                new_team = selected_pokemon + [rec['id']]
                                                st.session_state.selected_pokemon = new_team
                                                st.rerun()
                        elif 'error' in recs_only:
                            st.warning(f"Could not generate recommendations: {recs_only['error']}")
                    except Exception as e:
                        st.error(f"Error generating recommendations: {str(e)}")
            
        except Exception as e:
            st.error(f"Error analyzing team: {e}")
            st.write("Please select valid Pokémon IDs or check your team composition.")
    
    else:
        # Show sample teams
        st.subheader("Suggested Teams")
        
        sample_teams = [
            {
                'name': 'Balanced Power Team',
                'pokemon': [150, 6, 9, 65, 94, 130],  # Mewtwo, Charizard, Blastoise, Alakazam, Gengar, Gyarados
                'strategy': 'High BST Pokémon with diverse type coverage'
            },
            {
                'name': 'Type Specialist Team', 
                'pokemon': [25, 1, 4, 7, 144, 146],  # Pikachu, Bulbasaur, Charmander, Squirtle, Articuno, Moltres
                'strategy': 'Covers all major type advantages against Elite Four'
            }
        ]
        
        for team in sample_teams:
            with st.expander(f"{team['name']}"):
                team_pokemon = pokemon_df[pokemon_df['id'].isin(team['pokemon'])]
                st.write(f"**Strategy:** {team['strategy']}")
                st.dataframe(
                    team_pokemon[['name', 'type1', 'type2', 'base_stat_total']].rename(columns={
                        'name': 'Pokémon', 'type1': 'Type 1', 'type2': 'Type 2', 'base_stat_total': 'BST'
                    }),
                    hide_index=True
                )
