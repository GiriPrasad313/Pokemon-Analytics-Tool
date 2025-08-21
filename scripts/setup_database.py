"""
Setup script for initializing the Pokémon database
"""

import sqlite3
import os
import sys
import requests
import time

# Add the project root to Python path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)

try:
    from config.settings import Config
except ImportError:
    # Fallback configuration if config module not found
    class Config:
        DATABASE_URL = 'sqlite:///data/pokefresh.db'
        POKEAPI_BASE_URL = 'https://pokeapi.co/api/v2/'
        POKEAPI_RATE_LIMIT = 100

def create_database():
    """Create SQLite database with required tables"""
    
    # Handle database URL properly
    if hasattr(Config, 'DATABASE_URL') and Config.DATABASE_URL:
        if Config.DATABASE_URL.startswith('sqlite:///'):
            db_path = Config.DATABASE_URL.replace('sqlite:///', '')
        else:
            db_path = Config.DATABASE_URL
    else:
        # Fallback to default path
        db_path = os.path.join('data', 'pokefresh.db')
    
    # Make path absolute and ensure it's valid
    if not os.path.isabs(db_path):
        db_path = os.path.join(os.getcwd(), db_path)
    
    # Ensure directory exists
    db_dir = os.path.dirname(db_path)
    if db_dir:  # Only create directory if there's a directory component
        os.makedirs(db_dir, exist_ok=True)
    
    print(f"Creating database at: {db_path}")
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Create Pokemon table (Enhanced for Gen 1 focus)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS pokemon (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            type1 TEXT NOT NULL,
            type2 TEXT,
            hp INTEGER,
            attack INTEGER,
            defense INTEGER,
            sp_attack INTEGER,
            sp_defense INTEGER,
            speed INTEGER,
            base_stat_total INTEGER,
            height REAL,
            weight REAL,
            base_experience INTEGER,
            capture_rate INTEGER,
            growth_rate TEXT,
            egg_group1 TEXT,
            egg_group2 TEXT,
            gender_rate INTEGER,
            hatch_counter INTEGER,
            has_gender_differences BOOLEAN,
            form_switchable BOOLEAN,
            is_default BOOLEAN,
            order_id INTEGER,
            generation INTEGER DEFAULT 1
        )
    ''')
    
    # Create Enhanced Moves table for Gen 1
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS moves (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            type TEXT NOT NULL,
            power INTEGER,
            pp INTEGER,
            accuracy INTEGER,
            priority INTEGER,
            damage_class TEXT,
            effect_id INTEGER,
            effect_chance INTEGER,
            target TEXT,
            generation INTEGER DEFAULT 1,
            contest_type TEXT,
            contest_effect TEXT,
            effect_text TEXT
        )
    ''')
    
    # Create Abilities table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS abilities (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL UNIQUE,
            effect TEXT,
            short_effect TEXT,
            generation INTEGER DEFAULT 1
        )
    ''')
    
    # Create Pokemon-Abilities relationship table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS pokemon_abilities (
            pokemon_id INTEGER,
            ability_id INTEGER,
            is_hidden BOOLEAN DEFAULT FALSE,
            slot INTEGER,
            PRIMARY KEY (pokemon_id, ability_id),
            FOREIGN KEY (pokemon_id) REFERENCES pokemon (id),
            FOREIGN KEY (ability_id) REFERENCES abilities (id)
        )
    ''')
    
    # Create Pokemon Move Learning table (CRITICAL for team building)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS pokemon_moves (
            pokemon_id INTEGER,
            move_id INTEGER,
            version_group TEXT,
            level_learned INTEGER,
            learn_method TEXT,
            PRIMARY KEY (pokemon_id, move_id, version_group),
            FOREIGN KEY (pokemon_id) REFERENCES pokemon (id),
            FOREIGN KEY (move_id) REFERENCES moves (id)
        )
    ''')
    
    # Create Game Versions table for Gen 1
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS versions (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            generation INTEGER DEFAULT 1,
            version_group TEXT
        )
    ''')
    
    # Create Types table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS types (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL UNIQUE
        )
    ''')
    
    # Create Type Effectiveness table (Enhanced)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS type_effectiveness (
            damage_type TEXT,
            target_type TEXT,
            damage_factor INTEGER,
            PRIMARY KEY (damage_type, target_type)
        )
    ''')
    
    # Create Teams table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS teams (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            strategy TEXT,
            tier TEXT,
            creator TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create Team Members table (Enhanced for competitive details)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS team_members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            team_id INTEGER,
            pokemon_id INTEGER,
            nickname TEXT,
            level INTEGER DEFAULT 50,
            nature TEXT,
            ability TEXT,
            item TEXT,
            move1 TEXT,
            move2 TEXT,
            move3 TEXT,
            move4 TEXT,
            FOREIGN KEY (team_id) REFERENCES teams (id),
            FOREIGN KEY (pokemon_id) REFERENCES pokemon (id)
        )
    ''')
    
    # Populate Gen 1 reference data from API
    populate_gen1_reference_data(cursor)
    
    conn.commit()
    conn.close()
    
    print(f"Database created successfully at {db_path}")
    print("Tables created: pokemon, moves, abilities, pokemon_abilities, pokemon_moves, versions, types, type_effectiveness, teams, team_members")
    print("Gen 1 reference data populated from PokéAPI: types, versions, type effectiveness chart")
    print("Database ready for Gen 1 Pokémon data collection!")

def fetch_type_effectiveness_from_api():
    """Fetch type effectiveness data from PokéAPI"""
    print("Fetching type effectiveness data from PokéAPI...")
    
    base_url = "https://pokeapi.co/api/v2/"
    type_effectiveness_data = []
    
    # Get all Gen 1 types
    gen1_types = [
        'normal', 'fighting', 'flying', 'poison', 'ground', 'rock', 
        'bug', 'ghost', 'fire', 'water', 'grass', 'electric', 
        'psychic', 'ice', 'dragon'
    ]
    
    for type_name in gen1_types:
        try:
            print(f"Fetching data for {type_name} type...")
            response = requests.get(f"{base_url}type/{type_name}/")
            
            if response.status_code == 200:
                type_data = response.json()
                damage_relations = type_data['damage_relations']
                
                # Double damage to (2x effectiveness)
                for target in damage_relations['double_damage_to']:
                    type_effectiveness_data.append((type_name, target['name'], 200))
                
                # Half damage to (0.5x effectiveness)
                for target in damage_relations['half_damage_to']:
                    type_effectiveness_data.append((type_name, target['name'], 50))
                
                # No damage to (0x effectiveness)
                for target in damage_relations['no_damage_to']:
                    type_effectiveness_data.append((type_name, target['name'], 0))
                
                # Normal effectiveness (1x) - we'll fill this for all missing combinations
                # This will be handled after we collect all special cases
                
            else:
                print(f"Error fetching data for {type_name}: {response.status_code}")
                
            # Rate limiting - be respectful to the API
            time.sleep(0.1)
            
        except Exception as e:
            print(f"Error fetching type data for {type_name}: {e}")
    
    # Add normal effectiveness (100) for all type combinations not already specified
    all_combinations = [(attacking, defending) for attacking in gen1_types for defending in gen1_types]
    specified_combinations = set((attacking, defending) for attacking, defending, _ in type_effectiveness_data)
    
    for attacking, defending in all_combinations:
        if (attacking, defending) not in specified_combinations:
            type_effectiveness_data.append((attacking, defending, 100))
    
    print(f"Collected {len(type_effectiveness_data)} type effectiveness relationships")
    return type_effectiveness_data

def populate_gen1_reference_data(cursor):
    """Populate Gen 1 reference data from PokéAPI"""
    # Insert Gen 1 Versions
    gen1_versions = [
        (1, 'red', 1, 'red-blue'),
        (2, 'blue', 1, 'red-blue'),
        (3, 'yellow', 1, 'yellow')
    ]
    
    cursor.executemany('''
        INSERT OR IGNORE INTO versions (id, name, generation, version_group)
        VALUES (?, ?, ?, ?)
    ''', gen1_versions)
    
    # Insert Gen 1 Types
    gen1_types = [
        (1, 'normal'), (2, 'fighting'), (3, 'flying'), (4, 'poison'),
        (5, 'ground'), (6, 'rock'), (7, 'bug'), (8, 'ghost'),
        (9, 'fire'), (10, 'water'), (11, 'grass'), (12, 'electric'),
        (13, 'psychic'), (14, 'ice'), (15, 'dragon')
    ]
    
    cursor.executemany('''
        INSERT OR IGNORE INTO types (id, name)
        VALUES (?, ?)
    ''', gen1_types)
    
    # Fetch and insert type effectiveness data from API
    type_effectiveness_data = fetch_type_effectiveness_from_api()
    
    if type_effectiveness_data:
        cursor.executemany('''
            INSERT OR IGNORE INTO type_effectiveness (damage_type, target_type, damage_factor)
            VALUES (?, ?, ?)
        ''', type_effectiveness_data)
        print(f"Inserted {len(type_effectiveness_data)} type effectiveness relationships")
    else:
        print("Warning: No type effectiveness data retrieved from API")

if __name__ == "__main__":
    create_database()
