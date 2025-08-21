"""
Data collection script for gathering Gen 1 Pokémon data from PokéAPI
Focuses on the original 151 Pokémon with enhanced data for competitive analysis
"""

import requests
import pandas as pd
import time
import os
import sqlite3
import sys

# Add the project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

try:
    from config.settings import Config
except ImportError:
    # Fallback configuration if config module not found
    class Config:
        DATABASE_URL = 'sqlite:///pokefresh.db'
        POKEAPI_BASE_URL = 'https://pokeapi.co/api/v2/'
        POKEAPI_RATE_LIMIT = 100
        RAW_DATA_DIR = 'data/raw'

class PokemonDataCollector:
    """Collects Pokémon data from PokéAPI with focus on Gen 1"""
    
    def __init__(self):
        self.base_url = Config.POKEAPI_BASE_URL
        self.rate_limit = Config.POKEAPI_RATE_LIMIT
        self.collected_abilities = {}  # Cache to avoid duplicate ability calls
        self.collected_moves = {}      # Cache to avoid duplicate move calls
        
    def collect_pokemon_list(self, limit=1000):
        """Get list of all Pokémon"""
        url = f"{self.base_url}pokemon?limit={limit}"
        response = requests.get(url)
        
        if response.status_code == 200:
            data = response.json()
            return data['results']
        else:
            print(f"Error fetching Pokémon list: {response.status_code}")
            return []
    
    def get_pokemon_species_data(self, pokemon_id):
        """Get species data including breeding, capture rate, etc."""
        url = f"{self.base_url}pokemon-species/{pokemon_id}/"
        try:
            response = requests.get(url)
            if response.status_code == 200:
                return response.json()
        except Exception as e:
            print(f"Error fetching species data for ID {pokemon_id}: {e}")
        return None

    def get_ability_data(self, ability_url):
        """Get detailed ability information"""
        try:
            response = requests.get(ability_url)
            if response.status_code == 200:
                return response.json()
        except Exception as e:
            print(f"Error fetching ability data: {e}")
        return None

    def get_move_data(self, move_url):
        """Get detailed move information"""
        try:
            response = requests.get(move_url)
            if response.status_code == 200:
                return response.json()
        except Exception as e:
            print(f"Error fetching move data: {e}")
        return None

    def get_pokemon_details(self, pokemon_url):
        """Get detailed information for a specific Pokémon"""
        try:
            response = requests.get(pokemon_url)
            if response.status_code == 200:
                return response.json()
            else:
                print(f"Error fetching Pokémon details: {response.status_code}")
                return None
        except Exception as e:
            print(f"Error: {e}")
            return None
    
    def collect_enhanced_pokemon_data(self, limit=151):
        """Enhanced data collection for Gen 1 Pokémon (IDs 1-151)"""
        print(f"Collecting enhanced data for Gen 1 Pokémon (first {limit})...")
        
        all_data = {
            'pokemon': [],
            'abilities': [],
            'moves': [],
            'pokemon_abilities': [],
            'pokemon_moves': []
        }
        
        # Collect Gen 1 Pokémon specifically (IDs 1-151)
        for pokemon_id in range(1, min(limit + 1, 152)):  # Ensure we don't go beyond 151
            print(f"Processing Pokémon ID {pokemon_id} ({pokemon_id}/{min(limit, 151)})")
            
            # Get basic pokemon data
            pokemon_url = f"{self.base_url}pokemon/{pokemon_id}/"
            details = self.get_pokemon_details(pokemon_url)
            if not details:
                continue
                
            # Get species data
            species_data = self.get_pokemon_species_data(pokemon_id)
            
            if details and species_data:
                # Enhanced Pokemon info
                pokemon_info = {
                    'id': details['id'],
                    'name': details['name'],
                    'height': details['height'] / 10,  # Convert decimeters to meters
                    'weight': details['weight'] / 10,  # Convert hectograms to kg
                    'base_experience': details['base_experience'],
                    'order_id': details['order'],
                    'is_default': details['is_default'],
                    
                    # Stats
                    'hp': details['stats'][0]['base_stat'],
                    'attack': details['stats'][1]['base_stat'],
                    'defense': details['stats'][2]['base_stat'],
                    'sp_attack': details['stats'][3]['base_stat'],
                    'sp_defense': details['stats'][4]['base_stat'],
                    'speed': details['stats'][5]['base_stat'],
                    'base_stat_total': sum(stat['base_stat'] for stat in details['stats']),
                    
                    # Types
                    'type1': details['types'][0]['type']['name'],
                    'type2': details['types'][1]['type']['name'] if len(details['types']) > 1 else None,
                          # Species data (with safe fallbacks for optional fields)
                'capture_rate': species_data.get('capture_rate', 255),
                'growth_rate': species_data.get('growth_rate', {}).get('name', 'medium'),
                'gender_rate': species_data.get('gender_rate', -1),
                'hatch_counter': species_data.get('hatch_counter', 0),
                'has_gender_differences': species_data.get('has_gender_differences', False),
                'form_switchable': species_data.get('form_switchable', False),
                'generation': 1
                }
                
                # Extract egg groups (with safe fallbacks)
                egg_groups = species_data.get('egg_groups', [])
                if egg_groups:
                    pokemon_info['egg_group1'] = egg_groups[0].get('name', 'unknown')
                    pokemon_info['egg_group2'] = egg_groups[1].get('name') if len(egg_groups) > 1 else None
                else:
                    pokemon_info['egg_group1'] = 'unknown'
                    pokemon_info['egg_group2'] = None
                
                all_data['pokemon'].append(pokemon_info)
                
                # Process abilities
                for ability_data in details['abilities']:
                    ability_name = ability_data['ability']['name']
                    ability_info = {
                        'pokemon_id': details['id'],
                        'ability_name': ability_name,
                        'is_hidden': ability_data['is_hidden'],
                        'slot': ability_data['slot']
                    }
                    all_data['pokemon_abilities'].append(ability_info)
                    
                    # Get detailed ability data (once per unique ability)
                    if ability_name not in self.collected_abilities:
                        ability_details = self.get_ability_data(ability_data['ability']['url'])
                        if ability_details:
                            # Get English effect text safely
                            effect = ""
                            short_effect = ""
                            for effect_entry in ability_details.get('effect_entries', []):
                                language = effect_entry.get('language', {})
                                if language.get('name') == 'en':
                                    effect = effect_entry.get('effect', '')
                                    short_effect = effect_entry.get('short_effect', '')
                                    break
                            
                            ability_full = {
                                'id': ability_details.get('id', 0),
                                'name': ability_details.get('name', ability_name),
                                'effect': effect,
                                'short_effect': short_effect,
                                'generation': 1  # Most abilities in Gen 1 are from Gen 1
                            }
                            all_data['abilities'].append(ability_full)
                            self.collected_abilities[ability_name] = ability_full
                
                # Process moves (filter for Gen 1 versions only)
                for move_data in details['moves']:
                    move_name = move_data['move']['name']
                    
                    # Filter for Gen 1 version groups only
                    gen1_versions = ['red-blue', 'yellow']
                    for version_detail in move_data['version_group_details']:
                        version_group = version_detail['version_group']['name']
                        
                        if version_group in gen1_versions:
                            move_learning = {
                                'pokemon_id': details['id'],
                                'move_name': move_name,
                                'version_group': version_group,
                                'level_learned': version_detail['level_learned_at'],
                                'learn_method': version_detail['move_learn_method']['name']
                            }
                            all_data['pokemon_moves'].append(move_learning)
                            
                            # Collect unique move details
                            if move_name not in self.collected_moves:
                                move_details = self.get_move_data(move_data['move']['url'])
                                if move_details:
                                    # Get English effect text safely
                                    effect_text = ""
                                    effect_entries = move_details.get('effect_entries', [])
                                    for effect_entry in effect_entries:
                                        language = effect_entry.get('language', {})
                                        if language.get('name') == 'en':
                                            effect_text = effect_entry.get('effect', '')
                                            break
                                    
                                    move_full = {
                                        'id': move_details.get('id', 0),
                                        'name': move_details.get('name', move_name),
                                        'type': move_details.get('type', {}).get('name', 'normal'),
                                        'power': move_details.get('power'),
                                        'pp': move_details.get('pp', 5),
                                        'accuracy': move_details.get('accuracy', 100),
                                        'priority': move_details.get('priority', 0),
                                        'damage_class': move_details.get('damage_class', {}).get('name', 'status'),
                                        'effect_id': move_details.get('effect', {}).get('id') if move_details.get('effect') else None,
                                        'effect_chance': move_details.get('effect_chance'),
                                        'target': move_details.get('target', {}).get('name', 'selected-pokemon'),
                                        'generation': 1,
                                        'effect_text': effect_text
                                    }
                                    all_data['moves'].append(move_full)
                                    self.collected_moves[move_name] = move_full
            
            # Rate limiting to be respectful to the API
            time.sleep(1 / self.rate_limit)
        
        return all_data
    
    def save_to_csv(self, all_data, base_filename='gen1_pokemon'):
        """Save collected data to CSV files"""
        # Ensure data directory exists
        os.makedirs(Config.RAW_DATA_DIR, exist_ok=True)
        
        saved_files = []
        for data_type, data_list in all_data.items():
            if data_list:  # Only save if we have data
                df = pd.DataFrame(data_list)
                filepath = os.path.join(Config.RAW_DATA_DIR, f'{base_filename}_{data_type}.csv')
                df.to_csv(filepath, index=False)
                saved_files.append(filepath)
                print(f"Saved {len(data_list)} {data_type} records to {filepath}")
        
        return saved_files
    
    def save_to_database(self, all_data):
        """Save collected data directly to the database"""
        db_path = Config.DATABASE_URL.replace('sqlite:///', '')
        
        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            
            # Insert Pokemon data
            if all_data['pokemon']:
                pokemon_columns = list(all_data['pokemon'][0].keys())
                placeholders = ', '.join(['?' for _ in pokemon_columns])
                columns_str = ', '.join(pokemon_columns)
                
                cursor.executemany(f'''
                    INSERT OR REPLACE INTO pokemon ({columns_str})
                    VALUES ({placeholders})
                ''', [tuple(p[col] for col in pokemon_columns) for p in all_data['pokemon']])
                print(f"Inserted {len(all_data['pokemon'])} Pokémon into database")
            
            # Insert Abilities data
            if all_data['abilities']:
                for ability in all_data['abilities']:
                    cursor.execute('''
                        INSERT OR REPLACE INTO abilities (id, name, effect, short_effect, generation)
                        VALUES (?, ?, ?, ?, ?)
                    ''', (ability['id'], ability['name'], ability['effect'], 
                          ability['short_effect'], ability['generation']))
                print(f"Inserted {len(all_data['abilities'])} abilities into database")
            
            # Insert Pokemon-Abilities relationships
            if all_data['pokemon_abilities']:
                for pa in all_data['pokemon_abilities']:
                    # Get ability_id from ability name
                    cursor.execute('SELECT id FROM abilities WHERE name = ?', (pa['ability_name'],))
                    result = cursor.fetchone()
                    if result:
                        ability_id = result[0]
                        cursor.execute('''
                            INSERT OR REPLACE INTO pokemon_abilities (pokemon_id, ability_id, is_hidden, slot)
                            VALUES (?, ?, ?, ?)
                        ''', (pa['pokemon_id'], ability_id, pa['is_hidden'], pa['slot']))
                print(f"Inserted {len(all_data['pokemon_abilities'])} Pokémon-ability relationships")
            
            # Insert Moves data
            if all_data['moves']:
                for move in all_data['moves']:
                    cursor.execute('''
                        INSERT OR REPLACE INTO moves (id, name, type, power, pp, accuracy, priority, 
                                                    damage_class, effect_id, effect_chance, target, 
                                                    generation, effect_text)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (move['id'], move['name'], move['type'], move['power'], move['pp'],
                          move['accuracy'], move['priority'], move['damage_class'],
                          move['effect_id'], move['effect_chance'], move['target'],
                          move['generation'], move['effect_text']))
                print(f"Inserted {len(all_data['moves'])} moves into database")
            
            # Insert Pokemon-Moves relationships
            if all_data['pokemon_moves']:
                for pm in all_data['pokemon_moves']:
                    # Get move_id from move name
                    cursor.execute('SELECT id FROM moves WHERE name = ?', (pm['move_name'],))
                    result = cursor.fetchone()
                    if result:
                        move_id = result[0]
                        cursor.execute('''
                            INSERT OR REPLACE INTO pokemon_moves (pokemon_id, move_id, version_group, 
                                                                level_learned, learn_method)
                            VALUES (?, ?, ?, ?, ?)
                        ''', (pm['pokemon_id'], move_id, pm['version_group'],
                              pm['level_learned'], pm['learn_method']))
                print(f"Inserted {len(all_data['pokemon_moves'])} Pokémon-move relationships")
            
            conn.commit()
            conn.close()
            print("Successfully saved all data to database!")
            
        except Exception as e:
            print(f"Error saving to database: {e}")
            if 'conn' in locals():
                conn.close()

def main():
    """Main collection process for Gen 1 Pokémon"""
    collector = PokemonDataCollector()
    
    print("=" * 60)
    print("STARTING GENERATION 1 POKÉMON DATA COLLECTION")
    print("=" * 60)
    print("Collecting data for the original 151 Pokémon...")
    print("This includes: Stats, Types, Abilities, Moves, and Breeding info")
    print("=" * 60)
    
    # Collect enhanced data for Gen 1 (original 151 Pokémon)
    all_pokemon_data = collector.collect_enhanced_pokemon_data(limit=151)
    
    if any(all_pokemon_data.values()):
        print("\n" + "=" * 60)
        print("DATA COLLECTION SUMMARY")
        print("=" * 60)
        
        for data_type, data_list in all_pokemon_data.items():
            print(f"{data_type.replace('_', ' ').title()}: {len(data_list)} records")
        
        # Save to CSV files
        print("\nSaving to CSV files...")
        csv_files = collector.save_to_csv(all_pokemon_data, 'gen1_pokemon')
        
        # Save to database
        print("\nSaving to database...")
        collector.save_to_database(all_pokemon_data)
        
        print("\n" + "=" * 60)
        print("GEN 1 DATA COLLECTION COMPLETED SUCCESSFULLY!")
        print("=" * 60)
        print("Ready for analytics and team building!")
        print("Your database now contains complete Gen 1 Pokémon data.")
        
    else:
        print("No data collected. Please check your internet connection and API access.")

if __name__ == "__main__":
    main()
