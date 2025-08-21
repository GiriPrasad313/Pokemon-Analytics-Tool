#!/usr/bin/env python3
"""
Scrape Gen 1 Pokemon data from pokemondb.net and rebuild the database
This will provide more accurate and complete Gen 1 data including TM moves
"""

import requests
from bs4 import BeautifulSoup
import sqlite3
import pandas as pd
import time
import re
from typing import Dict, List, Tuple
import json

class PokemonDBScraper:
    def __init__(self):
        self.base_url = "https://pokemondb.net"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        
        # Gen 1 Pokemon numbers (001-151)
        self.gen1_pokemon = list(range(1, 152))
        
        # Type effectiveness chart for Gen 1
        self.type_chart = {
            'normal': {'rock': 0.5, 'ghost': 0, 'steel': 0.5},
            'fire': {'fire': 0.5, 'water': 0.5, 'grass': 2, 'ice': 2, 'bug': 2, 'rock': 0.5, 'dragon': 0.5, 'steel': 2},
            'water': {'fire': 2, 'water': 0.5, 'grass': 0.5, 'ground': 2, 'rock': 2, 'dragon': 0.5},
            'electric': {'water': 2, 'electric': 0.5, 'grass': 0.5, 'ground': 0, 'flying': 2, 'dragon': 0.5},
            'grass': {'fire': 0.5, 'water': 2, 'grass': 0.5, 'poison': 0.5, 'ground': 2, 'flying': 0.5, 'bug': 0.5, 'rock': 2, 'dragon': 0.5, 'steel': 0.5},
            'ice': {'fire': 0.5, 'water': 0.5, 'grass': 2, 'ice': 0.5, 'ground': 2, 'flying': 2, 'dragon': 2, 'steel': 0.5},
            'fighting': {'normal': 2, 'ice': 2, 'poison': 0.5, 'flying': 0.5, 'psychic': 0.5, 'bug': 0.5, 'rock': 2, 'ghost': 0, 'dark': 2, 'steel': 2},
            'poison': {'grass': 2, 'poison': 0.5, 'ground': 0.5, 'rock': 0.5, 'ghost': 0.5, 'steel': 0},
            'ground': {'fire': 2, 'electric': 2, 'grass': 0.5, 'poison': 2, 'flying': 0, 'bug': 0.5, 'rock': 2, 'steel': 2},
            'flying': {'electric': 0.5, 'grass': 2, 'ice': 0.5, 'fighting': 2, 'bug': 2, 'rock': 0.5, 'steel': 0.5},
            'psychic': {'fighting': 2, 'poison': 2, 'psychic': 0.5, 'dark': 0, 'steel': 0.5},
            'bug': {'fire': 0.5, 'grass': 2, 'fighting': 0.5, 'poison': 0.5, 'flying': 0.5, 'psychic': 2, 'ghost': 0.5, 'dark': 2, 'steel': 0.5},
            'rock': {'fire': 2, 'ice': 2, 'fighting': 0.5, 'ground': 0.5, 'flying': 2, 'bug': 2, 'steel': 0.5},
            'ghost': {'normal': 0, 'psychic': 2, 'ghost': 2, 'dark': 0.5, 'steel': 0.5},
            'dragon': {'dragon': 2, 'steel': 0.5},
            'dark': {'fighting': 0.5, 'psychic': 2, 'ghost': 2, 'dark': 0.5, 'steel': 0.5},
            'steel': {'fire': 0.5, 'water': 0.5, 'electric': 0.5, 'ice': 2, 'rock': 2, 'steel': 0.5}
        }

    def get_pokemon_list(self) -> List[Dict]:
        """Get list of Gen 1 Pokemon with basic info"""
        print("Fetching Gen 1 Pokemon list...")
        
        url = f"{self.base_url}/pokedex/national"
        response = self.session.get(url)
        soup = BeautifulSoup(response.content, 'html.parser')
        
        pokemon_list = []
        
        # Find Pokemon entries
        for entry in soup.find_all('span', class_='infocard-lg-img'):
            link = entry.find('a')
            if link:
                pokemon_url = link['href']
                pokemon_name = link['title'].lower().replace(' ', '-')
                
                # Extract Pokemon number from URL or image
                number_match = re.search(r'/(\d+)/', pokemon_url)
                if number_match:
                    number = int(number_match.group(1))
                    if number in self.gen1_pokemon:
                        pokemon_list.append({
                            'id': number,
                            'name': pokemon_name,
                            'url': f"{self.base_url}{pokemon_url}"
                        })
        
        print(f"Found {len(pokemon_list)} Gen 1 Pokemon")
        return sorted(pokemon_list, key=lambda x: x['id'])

    def scrape_pokemon_data(self, pokemon: Dict) -> Dict:
        """Scrape detailed data for a single Pokemon"""
        print(f"Scraping data for {pokemon['name'].title()} (#{pokemon['id']:03d})...")
        
        try:
            response = self.session.get(pokemon['url'])
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Basic info
            data = {
                'id': pokemon['id'],
                'name': pokemon['name'],
                'type1': None,
                'type2': None,
                'base_stats': {},
                'abilities': [],
                'moves': {}
            }
            
            # Types
            type_links = soup.find_all('a', class_='type-icon')
            if type_links:
                data['type1'] = type_links[0].text.strip().lower()
                if len(type_links) > 1:
                    data['type2'] = type_links[1].text.strip().lower()
            
            # Base stats
            stat_table = soup.find('table', class_='vitals-table')
            if stat_table:
                for row in stat_table.find_all('tr'):
                    cells = row.find_all(['th', 'td'])
                    if len(cells) >= 2:
                        stat_name = cells[0].text.strip()
                        stat_value = cells[1].text.strip()
                        
                        if stat_name == 'HP':
                            data['base_stats']['hp'] = int(stat_value)
                        elif stat_name == 'Attack':
                            data['base_stats']['attack'] = int(stat_value)
                        elif stat_name == 'Defense':
                            data['base_stats']['defense'] = int(stat_value)
                        elif stat_name == 'Sp. Atk':
                            data['base_stats']['special_attack'] = int(stat_value)
                        elif stat_name == 'Sp. Def':
                            data['base_stats']['special_defense'] = int(stat_value)
                        elif stat_name == 'Speed':
                            data['base_stats']['speed'] = int(stat_value)
            
            # Moves - Focus on Gen 1 (Red/Blue/Yellow)
            moves_url = f"{pokemon['url']}/moves/1"  # Gen 1 moves
            moves_response = self.session.get(moves_url)
            moves_soup = BeautifulSoup(moves_response.content, 'html.parser')
            
            # Level-up moves
            level_up_section = moves_soup.find('h3', string=re.compile('Moves learnt by level up'))
            if level_up_section:
                table = level_up_section.find_next('table')
                if table:
                    data['moves']['level-up'] = self.parse_move_table(table)
            
            # TM moves
            tm_section = moves_soup.find('h3', string=re.compile('Moves learnt by TM'))
            if tm_section:
                table = tm_section.find_next('table')
                if table:
                    data['moves']['machine'] = self.parse_move_table(table, is_tm=True)
            
            time.sleep(0.5)  # Be respectful to the server
            return data
            
        except Exception as e:
            print(f"Error scraping {pokemon['name']}: {str(e)}")
            return None

    def parse_move_table(self, table, is_tm=False) -> List[Dict]:
        """Parse move table and extract move data"""
        moves = []
        
        for row in table.find_all('tr')[1:]:  # Skip header
            cells = row.find_all('td')
            if len(cells) >= 4:
                level = 1
                if not is_tm:
                    level_text = cells[0].text.strip()
                    if level_text.isdigit():
                        level = int(level_text)
                
                move_name = cells[1].text.strip().lower().replace(' ', '-')
                move_type = cells[2].text.strip().lower()
                power_text = cells[3].text.strip()
                accuracy_text = cells[4].text.strip() if len(cells) > 4 else '100'
                
                # Parse power
                power = None
                if power_text.isdigit():
                    power = int(power_text)
                elif power_text == '—':
                    power = 0  # Status move
                
                # Parse accuracy
                accuracy = None
                if accuracy_text.replace('%', '').isdigit():
                    accuracy = int(accuracy_text.replace('%', ''))
                
                moves.append({
                    'name': move_name,
                    'type': move_type,
                    'power': power,
                    'accuracy': accuracy,
                    'level_learned': level,
                    'learn_method': 'level-up' if not is_tm else 'machine'
                })
        
        return moves

    def scrape_move_data(self) -> Dict[str, Dict]:
        """Scrape comprehensive move data"""
        print("Scraping move data...")
        
        moves_url = f"{self.base_url}/move/generation/1"
        response = self.session.get(moves_url)
        soup = BeautifulSoup(response.content, 'html.parser')
        
        moves_data = {}
        
        # Find move table
        move_table = soup.find('table', class_='data-table')
        if move_table:
            for row in move_table.find_all('tr')[1:]:  # Skip header
                cells = row.find_all('td')
                if len(cells) >= 6:
                    move_name = cells[0].text.strip().lower().replace(' ', '-')
                    move_type = cells[1].text.strip().lower()
                    category = cells[2].text.strip().lower()
                    power_text = cells[3].text.strip()
                    accuracy_text = cells[4].text.strip()
                    pp_text = cells[5].text.strip()
                    
                    # Parse power
                    power = None
                    if power_text.isdigit():
                        power = int(power_text)
                    elif power_text == '—':
                        power = 0
                    
                    # Parse accuracy
                    accuracy = None
                    if accuracy_text.replace('%', '').isdigit():
                        accuracy = int(accuracy_text.replace('%', ''))
                    
                    # Parse PP
                    pp = None
                    if pp_text.isdigit():
                        pp = int(pp_text)
                    
                    moves_data[move_name] = {
                        'name': move_name,
                        'type': move_type,
                        'damage_class': category,
                        'power': power,
                        'accuracy': accuracy,
                        'pp': pp
                    }
        
        print(f"Scraped {len(moves_data)} moves")
        return moves_data

    def create_new_database(self, pokemon_data: List[Dict], moves_data: Dict):
        """Create a new database with scraped data"""
        print("Creating new database...")
        
        # Backup existing database
        try:
            import shutil
            shutil.copy('pokefresh.db', 'pokefresh_backup.db')
            print("Backed up existing database to pokefresh_backup.db")
        except:
            pass
        
        # Create new database
        conn = sqlite3.connect('pokefresh_new.db')
        cursor = conn.cursor()
        
        # Create tables
        cursor.execute('''
        CREATE TABLE pokemon (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            type1 TEXT NOT NULL,
            type2 TEXT,
            hp INTEGER NOT NULL,
            attack INTEGER NOT NULL,
            defense INTEGER NOT NULL,
            special_attack INTEGER NOT NULL,
            special_defense INTEGER NOT NULL,
            speed INTEGER NOT NULL,
            base_stat_total INTEGER NOT NULL,
            generation INTEGER DEFAULT 1
        )
        ''')
        
        cursor.execute('''
        CREATE TABLE moves (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            type TEXT NOT NULL,
            damage_class TEXT NOT NULL,
            power INTEGER,
            accuracy INTEGER,
            pp INTEGER
        )
        ''')
        
        cursor.execute('''
        CREATE TABLE pokemon_moves (
            pokemon_id INTEGER,
            move_id INTEGER,
            version_group TEXT DEFAULT 'red-blue',
            level_learned INTEGER DEFAULT 1,
            learn_method TEXT NOT NULL,
            PRIMARY KEY (pokemon_id, move_id, version_group),
            FOREIGN KEY (pokemon_id) REFERENCES pokemon (id),
            FOREIGN KEY (move_id) REFERENCES moves (id)
        )
        ''')
        
        cursor.execute('''
        CREATE TABLE type_effectiveness (
            damage_type TEXT NOT NULL,
            target_type TEXT NOT NULL,
            damage_factor INTEGER NOT NULL,
            PRIMARY KEY (damage_type, target_type)
        )
        ''')
        
        # Insert moves first
        move_id_map = {}
        move_id = 1
        
        for move_name, move_data in moves_data.items():
            cursor.execute('''
            INSERT INTO moves (id, name, type, damage_class, power, accuracy, pp)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (move_id, move_data['name'], move_data['type'], 
                  move_data['damage_class'], move_data['power'],
                  move_data['accuracy'], move_data['pp']))
            
            move_id_map[move_name] = move_id
            move_id += 1
        
        # Insert Pokemon data
        for pokemon in pokemon_data:
            if not pokemon or 'base_stats' not in pokemon:
                continue
                
            stats = pokemon['base_stats']
            bst = sum(stats.values())
            
            cursor.execute('''
            INSERT INTO pokemon (id, name, type1, type2, hp, attack, defense, 
                               special_attack, special_defense, speed, base_stat_total, generation)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (pokemon['id'], pokemon['name'], pokemon['type1'], pokemon['type2'],
                  stats.get('hp', 0), stats.get('attack', 0), stats.get('defense', 0),
                  stats.get('special_attack', 0), stats.get('special_defense', 0),
                  stats.get('speed', 0), bst, 1))
            
            # Insert move relationships
            for learn_method, moves in pokemon['moves'].items():
                for move in moves:
                    if move['name'] in move_id_map:
                        cursor.execute('''
                        INSERT OR IGNORE INTO pokemon_moves 
                        (pokemon_id, move_id, version_group, level_learned, learn_method)
                        VALUES (?, ?, ?, ?, ?)
                        ''', (pokemon['id'], move_id_map[move['name']], 'red-blue',
                              move['level_learned'], move['learn_method']))
        
        # Insert type effectiveness
        for attacking_type, matchups in self.type_chart.items():
            for defending_type, multiplier in matchups.items():
                damage_factor = int(multiplier * 100)
                cursor.execute('''
                INSERT INTO type_effectiveness (damage_type, target_type, damage_factor)
                VALUES (?, ?, ?)
                ''', (attacking_type, defending_type, damage_factor))
        
        conn.commit()
        conn.close()
        
        print("New database created successfully!")
        print("Saved as: pokefresh_new.db")
        print("Original backed up as: pokefresh_backup.db")

def main():
    """Main scraping function"""
    print("POKEMONDB.NET SCRAPER - GEN 1 DATABASE REBUILD")
    print("=" * 60)
    print("This will scrape comprehensive Gen 1 data including TM moves")
    print("WARNING: This process may take 10-15 minutes to complete")
    print()
    
    scraper = PokemonDBScraper()
    
    try:
        # Get Pokemon list
        pokemon_list = scraper.get_pokemon_list()
        
        # Scrape move data first
        moves_data = scraper.scrape_move_data()
        
        # Scrape detailed Pokemon data
        pokemon_data = []
        total_pokemon = len(pokemon_list)
        
        for i, pokemon in enumerate(pokemon_list, 1):
            print(f"Progress: {i}/{total_pokemon} ({i/total_pokemon*100:.1f}%)")
            data = scraper.scrape_pokemon_data(pokemon)
            if data:
                pokemon_data.append(data)
            
            # Progress update every 10 Pokemon
            if i % 10 == 0:
                print(f"Completed {i}/{total_pokemon} Pokemon...")
        
        # Create new database
        scraper.create_new_database(pokemon_data, moves_data)
        
        print("\nSCRAPING COMPLETE!")
        print(f"Scraped {len(pokemon_data)} Pokemon")
        print(f"Scraped {len(moves_data)} moves")
        print("Database with TM moves and accurate Gen 1 data created")
        print("\nNext steps:")
        print("1. Review pokefresh_new.db")
        print("2. If satisfied, replace pokefresh.db with pokefresh_new.db")
        print("3. Test the improved movesets!")
        
    except KeyboardInterrupt:
        print("\nScraping interrupted by user")
    except Exception as e:
        print(f"\nError during scraping: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
