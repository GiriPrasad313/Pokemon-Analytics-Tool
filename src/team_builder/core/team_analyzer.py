import sqlite3
import pandas as pd
import numpy as np
from typing import List, Dict, Tuple, Optional

class TeamAnalyzer:
    def __init__(self, db_path: str = 'C:/Users/girii/OneDrive/Documents/pokefresh/pokefresh.db'):
        self.db_path = db_path
        self.type_chart = self._load_type_chart()
        self.pokemon_data = self._load_pokemon_data()
        self.pokemon_moves = self._load_pokemon_moves()

    def _load_type_chart(self) -> Dict:
        conn = sqlite3.connect(self.db_path)
        te_df = pd.read_sql_query("SELECT * FROM type_effectiveness", conn)
        conn.close()

        type_chart = {}
        for _, row in te_df.iterrows():
            if row['damage_type'] not in type_chart:
                type_chart[row['damage_type']] = {}
            type_chart[row['damage_type']][row['target_type']] = row['damage_factor']/100
        return type_chart
    
    def _load_pokemon_data(self) -> pd.DataFrame:
        conn = sqlite3.connect(self.db_path)
        pokemon_df = pd.read_sql_query("SELECT * FROM pokemon WHERE generation = 1", conn)
        conn.close()
        return pokemon_df
    
    def _load_pokemon_moves(self) -> pd.DataFrame:
        """Load Pokemon moves data with move types - ALL LEVEL-UP MOVES (including status moves)"""
        conn = sqlite3.connect(self.db_path)
        query = """
        SELECT DISTINCT pm.pokemon_id, m.type as move_type, 
               COALESCE(m.power, 0) as power, m.name as move_name, 
               m.damage_class, pm.level_learned
        FROM pokemon_moves pm 
        JOIN moves m ON pm.move_id = m.id 
        JOIN pokemon p ON pm.pokemon_id = p.id
        WHERE p.generation = 1 AND pm.learn_method = 'level-up'
        ORDER BY pm.pokemon_id, pm.level_learned
        """
        moves_df = pd.read_sql_query(query, conn)
        conn.close()
        return moves_df
    
    def calculate_damage_multiplier(self, attacking_type: str, defending_types: List[str]) -> float:
        multiplier = 1.0
        for def_type in defending_types:
            if attacking_type in self.type_chart and def_type in self.type_chart[attacking_type]:
                multiplier *= self.type_chart[attacking_type][def_type]
        return multiplier
    
    def get_type_coverage(self, team_pokemon_ids: List[int]) -> Dict:
        """Analyze type coverage based on moves the team can learn, not just their types"""
        coverage = {}
        
        # Get all move types available to the team
        team_move_types = set()
        for pokemon_id in team_pokemon_ids:
            pokemon_moves = self.pokemon_moves[self.pokemon_moves['pokemon_id'] == pokemon_id]
            team_move_types.update(pokemon_moves['move_type'].unique())

        # Calculate coverage effectiveness based on moves
        all_types = ['normal', 'fire', 'water', 'electric', 'grass', 'ice',
                    'fighting', 'poison', 'ground', 'flying', 'psychic',
                    'bug', 'rock', 'ghost', 'dragon']
        
        for target_type in all_types:
            best_effectiveness = 0
            for attack_type in team_move_types:
                effectiveness = self.calculate_damage_multiplier(attack_type, [target_type])
                if effectiveness > best_effectiveness:
                    best_effectiveness = effectiveness
            coverage[target_type] = best_effectiveness

        return coverage

    def get_move_coverage_details(self, team_pokemon_ids: List[int]) -> Dict:
        """Get detailed information about which Pokemon can learn which move types"""
        move_details = {}
        
        for pokemon_id in team_pokemon_ids:
            pokemon = self.pokemon_data[self.pokemon_data['id'] == pokemon_id]
            if not pokemon.empty:
                pokemon_name = pokemon.iloc[0]['name']
                pokemon_moves = self.pokemon_moves[self.pokemon_moves['pokemon_id'] == pokemon_id]
                
                # Group moves by type
                move_types = {}
                for _, move in pokemon_moves.iterrows():
                    move_type = move['move_type']
                    if move_type not in move_types:
                        move_types[move_type] = []
                    move_types[move_type].append({
                        'name': move['move_name'],
                        'power': move['power'],
                        'damage_class': move.get('damage_class', 'unknown'),
                        'level_learned': move.get('level_learned', 1)
                    })
                
                move_details[pokemon_name] = move_types
        
        return move_details

    def get_best_moveset_suggestions(self, team_pokemon_ids: List[int]) -> Dict:
        """Suggest optimal 4-move movesets with proper diversity and coverage"""
        moveset_suggestions = {}
        
        all_types = ['normal', 'fire', 'water', 'electric', 'grass', 'ice',
                    'fighting', 'poison', 'ground', 'flying', 'psychic',
                    'bug', 'rock', 'ghost', 'dragon']
        
        for pokemon_id in team_pokemon_ids:
            pokemon = self.pokemon_data[self.pokemon_data['id'] == pokemon_id]
            if not pokemon.empty:
                pokemon_name = pokemon.iloc[0]['name']
                pokemon_type1 = pokemon.iloc[0]['type1']
                pokemon_type2 = pokemon.iloc[0].get('type2')
                pokemon_moves = self.pokemon_moves[self.pokemon_moves['pokemon_id'] == pokemon_id]
                
                if pokemon_moves.empty:
                    moveset_suggestions[pokemon_name] = []
                    continue
                
                # Calculate base scores for all moves
                move_evaluations = []
                for _, move in pokemon_moves.iterrows():
                    move_type = move['move_type']
                    power = move['power']
                    move_name = move['move_name']
                    damage_class = move.get('damage_class', 'physical')
                    level_learned = move.get('level_learned', 1)
                    
                    score = self._calculate_move_score(
                        move_name, move_type, power, damage_class, level_learned,
                        pokemon_type1, pokemon_type2, all_types
                    )
                    
                    move_evaluations.append({
                        'name': move_name,
                        'type': move_type,
                        'power': power,
                        'damage_class': damage_class,
                        'level_learned': level_learned,
                        'base_score': score,
                        'final_score': score
                    })
                
                # Apply diversity penalties and select optimal 4 moves
                optimal_moves = self._select_diverse_moveset(move_evaluations, pokemon_type1, pokemon_type2)
                moveset_suggestions[pokemon_name] = optimal_moves
        
        return moveset_suggestions
    
    def _calculate_move_score(self, move_name, move_type, power, damage_class, level_learned, 
                             pokemon_type1, pokemon_type2, all_types):
        """Calculate base score for a move before diversity penalties"""
        score = 0
        
        if power and power > 0:  # Damaging move
            move_lower = move_name.lower()
            
            # Special Gen 1 competitive move bonuses (before base power)
            if move_lower == 'body-slam':
                score += 35  # Premium neutral move (paralysis + solid damage)
            elif move_lower == 'seismic-toss':
                score += 32  # Consistent 100 damage regardless of stats
            elif move_lower in ['slash', 'razor-leaf', 'crabhammer']:
                score += 25  # High critical hit ratio moves
            elif move_lower in ['thunderbolt', 'flamethrower', 'ice-beam', 'psychic']:
                score += 20  # Premium reliable STAB moves
            elif move_lower == 'hyper-beam':
                score += 15  # Powerful but risky
            
            # Base Power Score (0-25 points, reduced since specials get bonuses)
            if power >= 150:
                score += 25
            elif power >= 100:
                score += 20
            elif power >= 80:
                score += 15
            elif power >= 60:
                score += 12
            elif power >= 40:
                score += 8
            else:
                score += 4
            
            # Type Coverage Score (0-30 points, reduced to balance with utility)
            coverage_count = 0
            for target_type in all_types:
                effectiveness = self.calculate_damage_multiplier(move_type, [target_type])
                if effectiveness >= 2.0:
                    coverage_count += 1
            
            if coverage_count >= 4:
                score += 30
            elif coverage_count == 3:
                score += 22
            elif coverage_count == 2:
                score += 15
            elif coverage_count == 1:
                score += 8
            
            # STAB Bonus (0-15 points)
            if move_type == pokemon_type1 or move_type == pokemon_type2:
                score += 15
                
        else:  # Status move
            # Status Move Utility Score (0-25 points)
            status_score = self._calculate_status_move_score(move_name)
            score += status_score
        
        # Early level bonus (moves learned early are more accessible)
        if level_learned <= 10:
            score += 5
        elif level_learned <= 20:
            score += 3
        
        return score
    
    def _calculate_status_move_score(self, move_name):
        """Calculate utility score for status moves - Gen 1 competitive focus"""
        move_lower = move_name.lower()
        
        # Tier 1: Game-breaking status moves in Gen 1
        if move_lower in ['sleep-powder', 'spore', 'hypnosis', 'sing', 'lovely-kiss']:
            return 30  # Sleep is absolutely broken in Gen 1
        elif move_lower in ['thunder-wave', 'stun-spore', 'glare']:
            return 25  # Paralysis is meta-defining
        
        # Tier 2: High-value utility 
        elif move_lower in ['substitute', 'recover', 'soft-boiled', 'rest']:
            return 22  # Substitute and recovery are premium
        elif move_lower in ['swords-dance', 'amnesia', 'agility', 'growth']:
            return 20  # Stat boosters (but situational)
        
        # Tier 3: Solid utility
        elif move_lower in ['toxic', 'poison-powder', 'will-o-wisp']:
            return 18  # DoT effects
        elif move_lower in ['confuse-ray', 'supersonic']:
            return 15  # Confusion in Gen 1
        elif move_lower in ['light-screen', 'reflect', 'haze', 'mist']:
            return 12  # Defensive utility
        
        # Tier 4: Situational/weak
        elif move_lower in ['double-team', 'minimize', 'sand-attack', 'smokescreen']:
            return 8   # Evasion (annoying but not reliable)
        elif move_lower in ['leer', 'growl', 'tail-whip', 'string-shot']:
            return 3   # Weak stat reducers
        else:
            return 10  # Other status moves (moderate default)
    
    def _select_diverse_moveset(self, move_evaluations, pokemon_type1, pokemon_type2):
        """Select 4 diverse moves with focus on QUALITY FIRST, then diversity"""
        
        pokemon_types = [pokemon_type1, pokemon_type2] if pokemon_type2 else [pokemon_type1]
        
        # STEP 1: Apply only STAB bonus (no penalties yet)
        for move in move_evaluations:
            move['final_score'] = move['base_score']
            
            # STAB bonus
            if move['type'] in pokemon_types:
                move['final_score'] += 10  # Reasonable STAB bonus
        
        # STEP 2: Sort by quality (best moves first)
        move_evaluations.sort(key=lambda x: x['final_score'], reverse=True)
        
        # STEP 3: Simple selection - pick best moves while avoiding 3+ same type
        selected_moves = []
        type_counts = {}
        
        for move in move_evaluations:
            if len(selected_moves) >= 4:
                break
                
            move_type = move['type']
            current_count = type_counts.get(move_type, 0)
            
            # Simple rule: Allow up to 2 moves per type, no more
            if current_count < 2:
                selected_moves.append(move)
                type_counts[move_type] = current_count + 1
        
        # STEP 4: If we don't have 4 moves yet, fill with remaining best moves
        while len(selected_moves) < 4 and len(selected_moves) < len(move_evaluations):
            for move in move_evaluations:
                if move not in selected_moves:
                    selected_moves.append(move)
                    break
        
        return selected_moves[:4]

    def get_coverage_suggestions(self, team_pokemon_ids: List[int], coverage_gaps: Dict) -> Dict:
        """Suggest specific moves to fill coverage gaps"""
        suggestions = {}
        
        for gap_type in coverage_gaps.keys():
            # Find moves that are super effective against this type
            effective_move_types = []
            all_types = ['normal', 'fire', 'water', 'electric', 'grass', 'ice',
                        'fighting', 'poison', 'ground', 'flying', 'psychic',
                        'bug', 'rock', 'ghost', 'dragon']
            
            for move_type in all_types:
                effectiveness = self.calculate_damage_multiplier(move_type, [gap_type])
                if effectiveness >= 2.0:
                    effective_move_types.append(move_type)
            
            # Find which team Pokemon can learn these moves
            pokemon_suggestions = []
            for pokemon_id in team_pokemon_ids:
                pokemon = self.pokemon_data[self.pokemon_data['id'] == pokemon_id]
                if not pokemon.empty:
                    pokemon_name = pokemon.iloc[0]['name']
                    pokemon_moves = self.pokemon_moves[self.pokemon_moves['pokemon_id'] == pokemon_id]
                    
                    available_moves = []
                    for move_type in effective_move_types:
                        type_moves = pokemon_moves[pokemon_moves['move_type'] == move_type]
                        if not type_moves.empty:
                            best_move = type_moves.loc[type_moves['power'].idxmax()]
                            available_moves.append({
                                'type': move_type,
                                'name': best_move['move_name'],
                                'power': best_move['power']
                            })
                    
                    if available_moves:
                        pokemon_suggestions.append({
                            'pokemon': pokemon_name,
                            'moves': available_moves
                        })
            
            if pokemon_suggestions:
                suggestions[gap_type] = pokemon_suggestions
        
        return suggestions

    def find_team_weaknesses(self, team_pokemon_ids: List[int]) -> Dict:
        """Find team weaknesses based on realistic threats (considering actual Pokemon and their movesets)"""
        weaknesses = {}
        
        # Get all Gen 1 Pokemon and their available move types
        all_gen1_pokemon = self.pokemon_data.copy()
        
        # For each potential threat Pokemon, get their available move types
        threat_move_types = set()
        for _, threat_pokemon in all_gen1_pokemon.iterrows():
            threat_id = threat_pokemon['id']
            threat_moves = self.pokemon_moves[self.pokemon_moves['pokemon_id'] == threat_id]
            threat_move_types.update(threat_moves['move_type'].unique())
        
        # Initialize weaknesses dict with only move types that actually exist
        for attack_type in threat_move_types:
            weaknesses[attack_type] = []
        
        # Check each team Pokemon's weaknesses against realistic threats
        for pokemon_id in team_pokemon_ids:
            pokemon = self.pokemon_data[self.pokemon_data['id'] == pokemon_id]
            if not pokemon.empty:
                poke = pokemon.iloc[0]
                defending_types = [poke['type1']]
                if pd.notna(poke['type2']):
                    defending_types.append(poke['type2'])

                # Check what damage each realistic attacking type does to this Pokemon
                for attack_type in threat_move_types:
                    damage = self.calculate_damage_multiplier(attack_type, defending_types)
                    weaknesses[attack_type].append({
                        'pokemon': poke['name'],
                        'damage_taken': damage
                    })
        
        return weaknesses
    
    def find_specific_threats(self, team_pokemon_ids: List[int], max_threats: int = 10) -> Dict:
        """Find specific Pokemon that pose major threats to the team - limited to top threats"""
        threat_evaluations = []
        
        # Get team Pokemon data
        team_pokemon = self.pokemon_data[self.pokemon_data['id'].isin(team_pokemon_ids)]
        
        # Check each potential opponent Pokemon
        for _, opponent in self.pokemon_data.iterrows():
            opponent_id = opponent['id']
            opponent_name = opponent['name']
            opponent_moves = self.pokemon_moves[self.pokemon_moves['pokemon_id'] == opponent_id]
            
            threatened_team_members = []
            threat_score = 0
            
            # Check if this opponent threatens team members
            for _, team_member in team_pokemon.iterrows():
                defending_types = [team_member['type1']]
                if pd.notna(team_member['type2']):
                    defending_types.append(team_member['type2'])
                
                # Check if opponent has moves super effective against this team member
                for _, move in opponent_moves.iterrows():
                    move_type = move['move_type']
                    effectiveness = self.calculate_damage_multiplier(move_type, defending_types)
                    
                    if effectiveness >= 2.0:  # Super effective
                        threatened_team_members.append({
                            'pokemon': team_member['name'],
                            'move_type': move_type,
                            'move_name': move['move_name'],
                            'effectiveness': effectiveness
                        })
                        # Calculate threat score based on effectiveness
                        threat_score += effectiveness * 10  # Base score from effectiveness
                        break  # One super effective move is enough to be a threat
            
            # Only consider Pokemon that threaten 3+ team members as major threats
            if len(threatened_team_members) >= 3:
                # Additional scoring factors
                threat_score += len(threatened_team_members) * 15  # Bonus for threatening more Pokemon
                threat_score += opponent['base_stat_total'] / 20  # Consider opponent's stats
                
                threat_evaluations.append({
                    'name': opponent_name,
                    'threatened_members': threatened_team_members,
                    'threat_score': threat_score
                })
        
        # Sort threats by score (highest threat first) and limit results
        threat_evaluations.sort(key=lambda x: x['threat_score'], reverse=True)
        top_threats = threat_evaluations[:max_threats]
        
        # Convert back to the expected format
        specific_threats = {}
        for threat in top_threats:
            specific_threats[threat['name']] = threat['threatened_members']
        
        return specific_threats
    
    def get_pokemon_recommendations(self, current_team_ids: List[int], max_recommendations: int = 8) -> Dict:
        """Recommend Pokemon to complete an incomplete team (3-5 members)"""
        if len(current_team_ids) < 3:
            raise ValueError("Team must have at least 3 Pokemon for recommendations")
        if len(current_team_ids) >= 6:
            raise ValueError("Team is already complete (6 Pokemon)")
        
        # Analyze current team
        current_analysis = self.analyze_team(current_team_ids, max_specific_threats=5, include_recommendations=False)  # Prevent recursion
        current_coverage = current_analysis['coverage']
        current_major_threats = current_analysis['major_threats']
        current_team_types = set()
        
        # Get current team types for diversity checking
        for pokemon_id in current_team_ids:
            pokemon = self.pokemon_data[self.pokemon_data['id'] == pokemon_id]
            if not pokemon.empty:
                poke = pokemon.iloc[0]
                current_team_types.add(poke['type1'])
                if pd.notna(poke['type2']):
                    current_team_types.add(poke['type2'])
        
        # Get all available Pokemon (excluding current team members)
        available_pokemon = self.pokemon_data[~self.pokemon_data['id'].isin(current_team_ids)]
        
        pokemon_evaluations = []
        
        for _, candidate in available_pokemon.iterrows():
            candidate_id = candidate['id']
            candidate_name = candidate['name']
            candidate_type1 = candidate['type1']
            candidate_type2 = candidate.get('type2')
            candidate_types = [candidate_type1]
            if pd.notna(candidate_type2):
                candidate_types.append(candidate_type2)
            
            # Calculate recommendation score
            score = self._calculate_pokemon_recommendation_score(
                candidate, candidate_types, current_coverage, current_major_threats, 
                current_team_types, current_team_ids
            )
            
            pokemon_evaluations.append({
                'id': candidate_id,
                'name': candidate_name,
                'types': candidate_types,
                'base_stat_total': candidate['base_stat_total'],
                'recommendation_score': score,
                'reasons': self._get_recommendation_reasons(
                    candidate, candidate_types, current_coverage, current_major_threats, current_team_types
                )
            })
        
        # Sort by recommendation score and return top recommendations
        pokemon_evaluations.sort(key=lambda x: x['recommendation_score'], reverse=True)
        top_recommendations = pokemon_evaluations[:max_recommendations]
        
        return {
            'recommendations': top_recommendations,
            'current_team_analysis': {
                'coverage_gaps': [t for t, eff in current_coverage.items() if eff < 1.0],
                'major_threats': list(current_major_threats.keys()),
                'team_score': current_analysis['team_score']
            }
        }
    
    def _calculate_pokemon_recommendation_score(self, candidate, candidate_types, current_coverage, 
                                              current_major_threats, current_team_types, current_team_ids):
        """Calculate how well a Pokemon complements the current team"""
        score = 0
        
        # Base stats bonus (0-30 points)
        bst = candidate['base_stat_total']
        if bst >= 550:
            score += 30
        elif bst >= 500:
            score += 25
        elif bst >= 450:
            score += 20
        elif bst >= 400:
            score += 15
        else:
            score += 10
        
        # Coverage improvement score (0-40 points)
        coverage_improvement = self._calculate_coverage_improvement(
            candidate['id'], current_team_ids, current_coverage
        )
        score += coverage_improvement
        
        # Defensive utility score (0-30 points) - resisting major threats
        defensive_value = self._calculate_defensive_value(candidate_types, current_major_threats)
        score += defensive_value
        
        # Type diversity bonus (0-15 points)
        type_diversity = self._calculate_type_diversity_bonus(candidate_types, current_team_types)
        score += type_diversity
        
        # Synergy bonus (0-10 points) - how well it works with current team
        synergy_bonus = self._calculate_synergy_bonus(candidate, current_team_ids)
        score += synergy_bonus
        
        return score
    
    def _calculate_coverage_improvement(self, candidate_id, current_team_ids, current_coverage):
        """Calculate how much this Pokemon improves type coverage"""
        # Test coverage with candidate added
        test_team = current_team_ids + [candidate_id]
        new_coverage = self.get_type_coverage(test_team)
        
        improvement_score = 0
        all_types = ['normal', 'fire', 'water', 'electric', 'grass', 'ice',
                    'fighting', 'poison', 'ground', 'flying', 'psychic',
                    'bug', 'rock', 'ghost', 'dragon']
        
        for type_name in all_types:
            old_effectiveness = current_coverage.get(type_name, 0)
            new_effectiveness = new_coverage.get(type_name, 0)
            
            # Reward significant improvements
            if old_effectiveness < 1.0 and new_effectiveness >= 2.0:
                improvement_score += 8  # Fills a major gap with super effective coverage
            elif old_effectiveness < 1.0 and new_effectiveness >= 1.0:
                improvement_score += 5  # Fills a gap with neutral coverage
            elif old_effectiveness < 2.0 and new_effectiveness >= 2.0:
                improvement_score += 3  # Improves existing coverage to super effective
        
        return min(40, improvement_score)  # Cap at 40 points
    
    def _calculate_defensive_value(self, candidate_types, current_major_threats):
        """Calculate defensive value against current major threats"""
        defensive_score = 0
        
        for threat_type in current_major_threats.keys():
            # Check if candidate resists this threat type
            damage_taken = self.calculate_damage_multiplier(threat_type, candidate_types)
            
            if damage_taken <= 0.5:  # Resists or is immune
                defensive_score += 8
            elif damage_taken < 1.0:  # Takes reduced damage
                defensive_score += 4
            elif damage_taken >= 2.0:  # Weak to this threat
                defensive_score -= 6  # Penalty for adding another weakness
        
        return max(0, min(30, defensive_score))  # Cap between 0-30
    
    def _calculate_type_diversity_bonus(self, candidate_types, current_team_types):
        """Bonus for adding new types to the team"""
        new_types = set(candidate_types) - current_team_types
        
        if len(new_types) >= 2:  # Both types are new
            return 15
        elif len(new_types) == 1:  # One new type
            return 10
        else:  # No new types
            return 5  # Small penalty for redundancy
    
    def _calculate_synergy_bonus(self, candidate, current_team_ids):
        """Calculate synergy with current team members"""
        synergy_score = 0
        
        # Get candidate's movepool
        candidate_moves = self.pokemon_moves[self.pokemon_moves['pokemon_id'] == candidate['id']]
        
        # Bonus for support moves that help the team
        support_moves = ['light-screen', 'reflect', 'heal-bell', 'aromatherapy', 
                        'thunder-wave', 'toxic', 'stealth-rock', 'spikes']
        
        for _, move in candidate_moves.iterrows():
            if move['move_name'].lower() in support_moves:
                synergy_score += 2
        
        # Role-based synergy (simplified)
        bst = candidate['base_stat_total']
        attack = candidate['attack']
        defense = candidate['defense']
        sp_attack = candidate['sp_attack']
        speed = candidate['speed']
        
        # Prefer balanced team composition
        if attack >= 100 or sp_attack >= 100:  # Offensive Pokemon
            synergy_score += 3
        if defense >= 100 or candidate['sp_defense'] >= 100:  # Defensive Pokemon
            synergy_score += 3
        if speed >= 100:  # Fast Pokemon
            synergy_score += 2
        
        return min(10, synergy_score)
    
    def _get_recommendation_reasons(self, candidate, candidate_types, current_coverage, 
                                   current_major_threats, current_team_types):
        """Generate human-readable reasons for recommending this Pokemon"""
        reasons = []
        
        # Check coverage improvements
        candidate_moves = self.pokemon_moves[self.pokemon_moves['pokemon_id'] == candidate['id']]
        move_types = set(candidate_moves['move_type'].unique())
        
        coverage_filled = []
        all_types = ['normal', 'fire', 'water', 'electric', 'grass', 'ice',
                    'fighting', 'poison', 'ground', 'flying', 'psychic',
                    'bug', 'rock', 'ghost', 'dragon']
        
        for move_type in move_types:
            for target_type in all_types:
                if current_coverage.get(target_type, 0) < 1.0:  # Current gap
                    effectiveness = self.calculate_damage_multiplier(move_type, [target_type])
                    if effectiveness >= 2.0:
                        coverage_filled.append(f"{target_type.title()}")
        
        if coverage_filled:
            unique_coverage = list(set(coverage_filled))[:3]  # Limit to 3 types
            reasons.append(f"Covers {', '.join(unique_coverage)} types")
        
        # Check defensive utility
        resistances = []
        for threat_type in current_major_threats.keys():
            damage_taken = self.calculate_damage_multiplier(threat_type, candidate_types)
            if damage_taken <= 0.5:
                resistances.append(f"{threat_type.title()}")
        
        if resistances:
            reasons.append(f"Resists {', '.join(resistances[:2])} attacks")
        
        # Check type diversity
        new_types = set(candidate_types) - current_team_types
        if new_types:
            type_word = "type" if len(new_types) == 1 else "types"
            reasons.append(f"Adds {'/'.join(t.title() for t in new_types)} {type_word}")
        
        # Check stats
        if candidate['base_stat_total'] >= 550:
            reasons.append("High base stats")
        elif candidate['base_stat_total'] >= 500:
            reasons.append("Solid stats")
        
        # Check for key stats
        if candidate['speed'] >= 100:
            reasons.append("High speed")
        if candidate['attack'] >= 120 or candidate['sp_attack'] >= 120:
            reasons.append("Strong offensive stats")
        if candidate['defense'] >= 100 and candidate['sp_defense'] >= 100:
            reasons.append("Great bulk")
        
        return reasons[:4]  # Limit to 4 reasons

    def get_team_recommendations_only(self, current_team_ids: List[int]) -> Dict:
        """Get just the Pokemon recommendations without full team analysis (for debugging/testing)"""
        if len(current_team_ids) < 3:
            return {'error': "Team must have at least 3 Pokemon for recommendations", 'recommendations': []}
        if len(current_team_ids) >= 6:
            return {'error': "Team is already complete (6 Pokemon)", 'recommendations': []}
        
        try:
            return self.get_pokemon_recommendations(current_team_ids)
        except Exception as e:
            return {
                'error': str(e),
                'recommendations': [],
                'current_team_analysis': {
                    'coverage_gaps': [],
                    'major_threats': [],
                    'team_score': 0
                }
            }
    
    def calculate_team_stats(self, team_pokemon_ids: List[int]) -> Dict:
        """Calculate aggregate team statistics"""
        team_pokemon = self.pokemon_data[self.pokemon_data['id'].isin(team_pokemon_ids)]
        
        return {
            'total_bst': team_pokemon['base_stat_total'].sum(),
            'avg_bst': team_pokemon['base_stat_total'].mean(),
            'avg_hp': team_pokemon['hp'].mean(),
            'avg_attack': team_pokemon['attack'].mean(),
            'avg_defense': team_pokemon['defense'].mean(),
            'avg_sp_attack': team_pokemon['sp_attack'].mean(),
            'avg_sp_defense': team_pokemon['sp_defense'].mean(),
            'avg_speed': team_pokemon['speed'].mean(),
            }
    def analyze_team(self, team_pokemon_ids: List[int], max_specific_threats: int = 10, 
                     include_recommendations: bool = True) -> Dict:
        """Complete team analysis"""
        if len(team_pokemon_ids) > 6:
            raise ValueError("Team cannot have more than 6 Pokemon")
        
        team_names = []
        for pokemon_id in team_pokemon_ids:
            pokemon = self.pokemon_data[self.pokemon_data['id'] == pokemon_id]
            if not pokemon.empty:
                team_names.append(pokemon.iloc[0]['name'].title())
        
        coverage = self.get_type_coverage(team_pokemon_ids)
        move_details = self.get_move_coverage_details(team_pokemon_ids)
        best_movesets = self.get_best_moveset_suggestions(team_pokemon_ids)
        weaknesses = self.find_team_weaknesses(team_pokemon_ids)
        specific_threats = self.find_specific_threats(team_pokemon_ids, max_specific_threats)
        stats = self.calculate_team_stats(team_pokemon_ids)
        
         # Identify major weaknesses (types that can hit multiple team members super effectively)
        major_threats = {}
        for attack_type, damages in weaknesses.items():
            affected_pokemon = [d['pokemon'] for d in damages if d['damage_taken'] >= 2.0]
            if len(affected_pokemon) >= 3:  # Threatens 3+ team members
                major_threats[attack_type] = affected_pokemon

        # Identify coverage gaps (types with poor offensive coverage)
        coverage_gaps = {t: eff for t, eff in coverage.items() if eff < 1.0}
        coverage_suggestions = self.get_coverage_suggestions(team_pokemon_ids, coverage_gaps)
        
        # Get Pokemon recommendations for incomplete teams
        pokemon_recommendations = None
        if include_recommendations and 3 <= len(team_pokemon_ids) < 6:
            try:
                pokemon_recommendations = self.get_pokemon_recommendations(team_pokemon_ids)
            except Exception as e:
                pokemon_recommendations = {
                    'error': str(e),
                    'recommendations': [],
                    'current_team_analysis': {
                        'coverage_gaps': [t for t, eff in coverage_gaps.items()],
                        'major_threats': list(major_threats.keys()),
                        'team_score': 0
                    }
                }
        
        result = {
            'team_names': team_names,
            'stats': stats,
            'coverage': coverage,
            'move_details': move_details,
            'best_movesets': best_movesets,
            'coverage_gaps': coverage_gaps,
            'coverage_suggestions': coverage_suggestions,
            'major_threats': major_threats,
            'specific_threats': specific_threats,
            'weaknesses': weaknesses,
            'team_score': self._calculate_team_score(coverage, major_threats, stats)
        }
        
        # Always add recommendations field for incomplete teams
        if 3 <= len(team_pokemon_ids) < 6:
            if pokemon_recommendations:
                result['pokemon_recommendations'] = pokemon_recommendations
            else:
                result['pokemon_recommendations'] = {
                    'recommendations': [],
                    'current_team_analysis': {
                        'coverage_gaps': [t for t, eff in coverage_gaps.items()],
                        'major_threats': list(major_threats.keys()),
                        'team_score': result['team_score']
                    }
                }
            
        return result
    def _calculate_team_score(self, coverage: Dict, threats: Dict, stats: Dict) -> float:
        """Calculate overall team effectiveness score (0-100)"""
        # Coverage score (40% weight)
        coverage_score = sum(min(eff, 2.0) for eff in coverage.values()) / (len(coverage) * 2.0) * 100
        
        # Defensive score (30% weight) - fewer major threats is better
        threat_penalty = len(threats) * 5  # -5 points per major threat type
        defensive_score = max(0, 100 - threat_penalty)
        
        # Stats score (30% weight)
        avg_bst = stats['avg_bst']
        stats_score = min(100, (avg_bst / 500) * 100)  # Normalize to 500 BST = 100%
        
        total_score = (coverage_score * 0.4) + (defensive_score * 0.3) + (stats_score * 0.3)
        return round(total_score, 1)
    
    def get_pokemon_recommendation_score(self, current_team_ids: List[int], pokemon_id: int) -> Dict:
        """Calculate recommendation score for a specific Pokemon"""
        try:
            # Check if Pokemon exists
            pokemon = self.pokemon_data[self.pokemon_data['id'] == pokemon_id]
            if pokemon.empty:
                return None
            
            candidate = pokemon.iloc[0]
            candidate_name = candidate['name']
            candidate_type1 = candidate['type1']
            candidate_type2 = candidate.get('type2')
            candidate_types = [candidate_type1]
            if pd.notna(candidate_type2):
                candidate_types.append(candidate_type2)
            
            # Get current team analysis for context
            current_analysis = self.analyze_team(current_team_ids, include_recommendations=False)
            current_coverage = current_analysis['coverage']
            current_major_threats = current_analysis['major_threats']
            current_team_types = set()
            
            # Get current team types
            for team_id in current_team_ids:
                team_pokemon = self.pokemon_data[self.pokemon_data['id'] == team_id]
                if not team_pokemon.empty:
                    poke = team_pokemon.iloc[0]
                    current_team_types.add(poke['type1'])
                    if pd.notna(poke['type2']):
                        current_team_types.add(poke['type2'])
            
            # Calculate recommendation score
            score = self._calculate_pokemon_recommendation_score(
                candidate, candidate_types, current_coverage, current_major_threats, 
                current_team_types, current_team_ids
            )
            
            # Get reasons
            reasons = self._get_recommendation_reasons(
                candidate, candidate_types, current_coverage, current_major_threats, current_team_types
            )
            
            return {
                'id': pokemon_id,
                'name': candidate_name,
                'types': candidate_types,
                'base_stat_total': candidate['base_stat_total'],
                'recommendation_score': score,
                'reasons': reasons
            }
            
        except Exception as e:
            return None