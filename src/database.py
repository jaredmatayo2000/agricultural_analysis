# src/database.py
import sqlite3
import pandas as pd
import numpy as np
from typing import Optional, Dict, List, Any, Tuple
from datetime import datetime, timedelta
from pathlib import Path
import logging
from contextlib import contextmanager
import json

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AgriculturalDatabase:
    """SQLite database handler for agricultural data"""
    
    def __init__(self, db_path: str = "data/agricultural.db", echo: bool = False):
        self.db_path = db_path
        self.echo = echo
        
        # Ensure data directory exists
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        
        # Initialize database
        self._init_database()
    
    @contextmanager
    def get_connection(self):
        """Context manager for database connections"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        if self.echo:
            conn.set_trace_callback(print)
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
    
    def _init_database(self):
        """Initialize database schema"""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Crop yield table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS crop_yield_historical (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    year INTEGER NOT NULL,
                    crop_type TEXT NOT NULL,
                    region TEXT NOT NULL,
                    yield_kg_per_ha REAL NOT NULL,
                    harvest_date DATE,
                    area_harvested_ha REAL,
                    production_tonnes REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(year, crop_type, region)
                )
            """)
            
            # Weather data table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS daily_weather (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    date DATE NOT NULL,
                    region TEXT NOT NULL,
                    avg_temperature_celsius REAL,
                    max_temperature_celsius REAL,
                    min_temperature_celsius REAL,
                    total_precipitation_mm REAL,
                    avg_humidity_percent REAL,
                    avg_soil_moisture_percent REAL,
                    solar_radiation_mj_m2 REAL,
                    wind_speed_ms REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(date, region)
                )
            """)
            
            # Soil characteristics table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS soil_characteristics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    region TEXT NOT NULL UNIQUE,
                    soil_type TEXT,
                    ph_level REAL,
                    nitrogen_mg_kg REAL,
                    phosphorus_mg_kg REAL,
                    potassium_mg_kg REAL,
                    organic_matter_percent REAL,
                    cation_exchange_capacity REAL,
                    depth_cm INTEGER,
                    sampling_date DATE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Agricultural practices table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS agricultural_practices (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    year INTEGER NOT NULL,
                    region TEXT NOT NULL,
                    crop_type TEXT NOT NULL,
                    irrigation_used BOOLEAN,
                    fertilizer_n_kg_ha REAL,
                    fertilizer_p_kg_ha REAL,
                    fertilizer_k_kg_ha REAL,
                    pesticide_used BOOLEAN,
                    tillage_type TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(year, region, crop_type)
                )
            """)
            
            # Create indexes for better query performance
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_yield_year ON crop_yield_historical(year)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_yield_region ON crop_yield_historical(region)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_yield_crop ON crop_yield_historical(crop_type)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_weather_date ON daily_weather(date)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_weather_region ON daily_weather(region)")
            
            logger.info("Database initialized successfully")
    
    def insert_crop_yield(self, df: pd.DataFrame) -> int:
        """Insert crop yield data into database"""
        with self.get_connection() as conn:
            df.to_sql('crop_yield_historical', conn, if_exists='append', index=False)
            return len(df)
    
    def insert_weather_data(self, df: pd.DataFrame) -> int:
        """Insert weather data into database"""
        with self.get_connection() as conn:
            df.to_sql('daily_weather', conn, if_exists='append', index=False)
            return len(df)
    
    def insert_soil_data(self, df: pd.DataFrame) -> int:
        """Insert soil data into database"""
        with self.get_connection() as conn:
            df.to_sql('soil_characteristics', conn, if_exists='replace', index=False)
            return len(df)
    
    def insert_agricultural_practices(self, df: pd.DataFrame) -> int:
        """Insert agricultural practices data"""
        with self.get_connection() as conn:
            df.to_sql('agricultural_practices', conn, if_exists='append', index=False)
            return len(df)
    
    def get_crop_yield_data(self, 
                           start_year: Optional[int] = None, 
                           end_year: Optional[int] = None,
                           crop_types: Optional[List[str]] = None,
                           regions: Optional[List[str]] = None) -> pd.DataFrame:
        """Retrieve crop yield data with filters"""
        
        query = "SELECT * FROM crop_yield_historical WHERE 1=1"
        params = []
        
        if start_year:
            query += " AND year >= ?"
            params.append(start_year)
        if end_year:
            query += " AND year <= ?"
            params.append(end_year)
        if crop_types:
            placeholders = ','.join(['?' for _ in crop_types])
            query += f" AND crop_type IN ({placeholders})"
            params.extend(crop_types)
        if regions:
            placeholders = ','.join(['?' for _ in regions])
            query += f" AND region IN ({placeholders})"
            params.extend(regions)
        
        query += " ORDER BY year, crop_type, region"
        
        with self.get_connection() as conn:
            return pd.read_sql_query(query, conn, params=params)
    
    def get_weather_data(self,
                        start_date: Optional[str] = None,
                        end_date: Optional[str] = None,
                        region: Optional[str] = None) -> pd.DataFrame:
        """Retrieve weather data with filters"""
        
        query = "SELECT * FROM daily_weather WHERE 1=1"
        params = []
        
        if start_date:
            query += " AND date >= ?"
            params.append(start_date)
        if end_date:
            query += " AND date <= ?"
            params.append(end_date)
        if region:
            query += " AND region = ?"
            params.append(region)
        
        query += " ORDER BY date, region"
        
        with self.get_connection() as conn:
            return pd.read_sql_query(query, conn, params=params)
    
    def get_soil_data(self, region: Optional[str] = None) -> pd.DataFrame:
        """Retrieve soil data"""
        
        query = "SELECT * FROM soil_characteristics"
        params = []
        
        if region:
            query += " WHERE region = ?"
            params.append(region)
        
        with self.get_connection() as conn:
            return pd.read_sql_query(query, conn, params=params)
    
    def get_agricultural_practices(self,
                                  year: Optional[int] = None,
                                  region: Optional[str] = None) -> pd.DataFrame:
        """Retrieve agricultural practices data"""
        
        query = "SELECT * FROM agricultural_practices WHERE 1=1"
        params = []
        
        if year:
            query += " AND year = ?"
            params.append(year)
        if region:
            query += " AND region = ?"
            params.append(region)
        
        with self.get_connection() as conn:
            return pd.read_sql_query(query, conn, params=params)
    
    def get_yield_weather_joined(self,
                                start_year: int,
                                end_year: int,
                                time_window_days: int = 30) -> pd.DataFrame:
        """Join yield data with weather and soil data for modeling"""
        
        query = """
        WITH yearly_weather AS (
            SELECT 
                region,
                strftime('%Y', date) as year,
                AVG(avg_temperature_celsius) as avg_temperature,
                SUM(total_precipitation_mm) as total_precipitation,
                AVG(avg_humidity_percent) as avg_humidity,
                AVG(avg_soil_moisture_percent) as avg_soil_moisture,
                AVG(solar_radiation_mj_m2) as solar_radiation
            FROM daily_weather
            WHERE strftime('%Y', date) BETWEEN ? AND ?
            GROUP BY region, strftime('%Y', date)
        )
        SELECT 
            y.crop_type,
            y.region,
            y.year,
            y.yield_kg_per_ha as avg_yield,
            w.avg_temperature,
            w.total_precipitation,
            w.avg_humidity,
            w.avg_soil_moisture,
            w.solar_radiation,
            s.ph_level as ph,
            s.nitrogen_mg_kg as nitrogen,
            s.phosphorus_mg_kg as phosphorus,
            s.potassium_mg_kg as potassium,
            s.organic_matter_percent as organic_matter,
            p.irrigation_used,
            p.fertilizer_n_kg_ha,
            p.pesticide_used
        FROM crop_yield_historical y
        LEFT JOIN yearly_weather w 
            ON y.region = w.region AND CAST(y.year AS TEXT) = w.year
        LEFT JOIN soil_characteristics s
            ON y.region = s.region
        LEFT JOIN agricultural_practices p
            ON y.region = p.region AND y.year = p.year AND y.crop_type = p.crop_type
        WHERE y.year BETWEEN ? AND ?
        """
        
        with self.get_connection() as conn:
            return pd.read_sql_query(query, conn, params=[start_year, end_year, start_year, end_year])
    
    def get_table_statistics(self) -> Dict:
        """Get statistics about database tables"""
        
        stats = {}
        tables = ['crop_yield_historical', 'daily_weather', 'soil_characteristics', 'agricultural_practices']
        
        with self.get_connection() as conn:
            cursor = conn.cursor()
            for table in tables:
                cursor.execute(f"SELECT COUNT(*) FROM {table}")
                stats[f'{table}_count'] = cursor.fetchone()[0]
                
                # Get schema info
                cursor.execute(f"PRAGMA table_info({table})")
                stats[f'{table}_columns'] = [row[1] for row in cursor.fetchall()]
        
        return stats
    
    def execute_custom_query(self, query: str, params: Optional[Tuple] = None) -> pd.DataFrame:
        """Execute a custom SQL query"""
        with self.get_connection() as conn:
            return pd.read_sql_query(query, conn, params=params)
    
    def backup_database(self, backup_path: Optional[str] = None):
        """Create a backup of the database"""
        if backup_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_path = f"data/backups/agricultural_backup_{timestamp}.db"
        
        Path(backup_path).parent.mkdir(parents=True, exist_ok=True)
        
        with self.get_connection() as conn:
            backup_conn = sqlite3.connect(backup_path)
            conn.backup(backup_conn)
            backup_conn.close()
        
        logger.info(f"Database backed up to {backup_path}")
        return backup_path