# scripts/generate_synthetic_data.py
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from faker import Faker
import random
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).parent.parent))

from src.database import AgriculturalDatabase

fake = Faker()
np.random.seed(42)
random.seed(42)

class SyntheticDataGenerator:
    """Generate synthetic agricultural data for testing and analysis"""
    
    def __init__(self, db: AgriculturalDatabase):
        self.db = db
        self.regions = ['North', 'South', 'East', 'West', 'Central']
        self.crop_types = ['Wheat', 'Corn', 'Soybeans', 'Rice', 'Barley']
        self.soil_types = ['Loam', 'Clay', 'Sandy', 'Silt', 'Peat']
        self.tillage_types = ['Conventional', 'Reduced', 'No-till']
        
    def generate_crop_yield_data(self, start_year: int = 2010, end_year: int = 2023):
        """Generate synthetic crop yield data"""
        
        data = []
        
        for year in range(start_year, end_year + 1):
            for region in self.regions:
                for crop in self.crop_types:
                    # Base yield with regional and crop-specific factors
                    base_yield = {
                        'Wheat': 3500,
                        'Corn': 8000,
                        'Soybeans': 3000,
                        'Rice': 4500,
                        'Barley': 3200
                    }[crop]
                    
                    # Regional modifier
                    region_modifier = {
                        'North': 0.9,
                        'South': 1.1,
                        'East': 1.0,
                        'West': 0.95,
                        'Central': 1.05
                    }[region]
                    
                    # Yearly trend (improvement over time)
                    year_trend = 1 + (year - start_year) * 0.02
                    
                    # Random variation
                    random_variation = np.random.normal(1, 0.1)
                    
                    # Calculate yield
                    yield_value = base_yield * region_modifier * year_trend * random_variation
                    
                    # Random harvest date in harvest season (August-October)
                    harvest_month = random.randint(8, 10)
                    harvest_day = random.randint(1, 28)
                    harvest_date = datetime(year, harvest_month, harvest_day).strftime('%Y-%m-%d')
                    
                    data.append({
                        'year': year,
                        'crop_type': crop,
                        'region': region,
                        'yield_kg_per_ha': round(yield_value, 2),
                        'harvest_date': harvest_date,
                        'area_harvested_ha': round(random.uniform(1000, 10000), 2),
                        'production_tonnes': round(yield_value * random.uniform(1000, 10000) / 1000, 2)
                    })
        
        df = pd.DataFrame(data)
        self.db.insert_crop_yield(df)
        print(f"Generated {len(df)} crop yield records")
        return df
    
    def generate_weather_data(self, start_year: int = 2010, end_year: int = 2023):
        """Generate synthetic daily weather data"""
        
        data = []
        
        for year in range(start_year, end_year + 1):
            for region in self.regions:
                # Regional climate characteristics
                region_climate = {
                    'North': {'temp_base': 12, 'precip_base': 600, 'humidity_base': 70},
                    'South': {'temp_base': 22, 'precip_base': 800, 'humidity_base': 75},
                    'East': {'temp_base': 15, 'precip_base': 1000, 'humidity_base': 80},
                    'West': {'temp_base': 18, 'precip_base': 400, 'humidity_base': 60},
                    'Central': {'temp_base': 17, 'precip_base': 700, 'humidity_base': 72}
                }
                
                climate = region_climate[region]
                
                # Generate daily data
                start_date = datetime(year, 1, 1)
                end_date = datetime(year, 12, 31)
                current_date = start_date
                
                while current_date <= end_date:
                    # Seasonal variation
                    day_of_year = current_date.timetuple().tm_yday
                    seasonal_factor = np.sin((day_of_year - 80) * 2 * np.pi / 365)  # Peak in summer
                    
                    temperature = climate['temp_base'] + seasonal_factor * 10 + np.random.normal(0, 2)
                    precipitation = max(0, climate['precip_base'] / 365 * (1 + seasonal_factor) + np.random.exponential(2))
                    humidity = climate['humidity_base'] + seasonal_factor * 10 + np.random.normal(0, 5)
                    soil_moisture = max(0, min(100, humidity * 0.7 + np.random.normal(0, 5)))
                    solar_radiation = max(0, 15 * (1 + seasonal_factor) + np.random.normal(0, 2))
                    wind_speed = np.random.exponential(3)
                    
                    data.append({
                        'date': current_date.strftime('%Y-%m-%d'),
                        'region': region,
                        'avg_temperature_celsius': round(max(-10, min(45, temperature)), 2),
                        'max_temperature_celsius': round(temperature + np.random.uniform(2, 5), 2),
                        'min_temperature_celsius': round(temperature - np.random.uniform(2, 5), 2),
                        'total_precipitation_mm': round(precipitation, 2),
                        'avg_humidity_percent': round(max(0, min(100, humidity)), 2),
                        'avg_soil_moisture_percent': round(soil_moisture, 2),
                        'solar_radiation_mj_m2': round(solar_radiation, 2),
                        'wind_speed_ms': round(wind_speed, 2)
                    })
                    
                    current_date += timedelta(days=1)
        
        df = pd.DataFrame(data)
        self.db.insert_weather_data(df)
        print(f"Generated {len(df)} weather records")
        return df
    
    def generate_soil_data(self):
        """Generate synthetic soil characteristics data"""
        
        data = []
        
        for region in self.regions:
            # Soil characteristics vary by region
            region_soil = {
                'North': {'ph': 6.2, 'n': 120, 'p': 45, 'k': 180, 'om': 3.5, 'cec': 15},
                'South': {'ph': 6.8, 'n': 150, 'p': 55, 'k': 200, 'om': 2.8, 'cec': 18},
                'East': {'ph': 5.8, 'n': 100, 'p': 35, 'k': 150, 'om': 4.2, 'cec': 12},
                'West': {'ph': 7.2, 'n': 80, 'p': 25, 'k': 120, 'om': 1.8, 'cec': 10},
                'Central': {'ph': 6.5, 'n': 130, 'p': 50, 'k': 190, 'om': 3.2, 'cec': 16}
            }
            
            soil = region_soil[region]
            
            data.append({
                'region': region,
                'soil_type': random.choice(self.soil_types),
                'ph_level': round(soil['ph'] + np.random.normal(0, 0.3), 2),
                'nitrogen_mg_kg': round(soil['n'] + np.random.normal(0, 15), 2),
                'phosphorus_mg_kg': round(soil['p'] + np.random.normal(0, 8), 2),
                'potassium_mg_kg': round(soil['k'] + np.random.normal(0, 20), 2),
                'organic_matter_percent': round(soil['om'] + np.random.normal(0, 0.5), 2),
                'cation_exchange_capacity': round(soil['cec'] + np.random.normal(0, 2), 2),
                'depth_cm': random.choice([30, 60, 100]),
                'sampling_date': datetime.now().strftime('%Y-%m-%d')
            })
        
        df = pd.DataFrame(data)
        self.db.insert_soil_data(df)
        print(f"Generated {len(df)} soil records")
        return df
    
    def generate_agricultural_practices(self, start_year: int = 2010, end_year: int = 2023):
        """Generate synthetic agricultural practices data"""
        
        data = []
        
        for year in range(start_year, end_year + 1):
            for region in self.regions:
                for crop in self.crop_types:
                    # Adoption rates increase over time
                    adoption_factor = min(0.9, 0.3 + (year - start_year) * 0.05)
                    
                    irrigation_used = random.random() < (0.4 + adoption_factor * 0.3)
                    pesticide_used = random.random() < (0.6 + adoption_factor * 0.2)
                    
                    # Fertilizer application rates
                    base_n = 100
                    base_p = 50
                    base_k = 75
                    
                    n_rate = base_n * (1 + adoption_factor * 0.5) + np.random.normal(0, 15)
                    p_rate = base_p * (1 + adoption_factor * 0.3) + np.random.normal(0, 10)
                    k_rate = base_k * (1 + adoption_factor * 0.4) + np.random.normal(0, 12)
                    
                    data.append({
                        'year': year,
                        'region': region,
                        'crop_type': crop,
                        'irrigation_used': irrigation_used,
                        'fertilizer_n_kg_ha': round(max(0, n_rate), 2),
                        'fertilizer_p_kg_ha': round(max(0, p_rate), 2),
                        'fertilizer_k_kg_ha': round(max(0, k_rate), 2),
                        'pesticide_used': pesticide_used,
                        'tillage_type': random.choice(self.tillage_types)
                    })
        
        df = pd.DataFrame(data)
        self.db.insert_agricultural_practices(df)
        print(f"Generated {len(df)} agricultural practices records")
        return df
    
    def generate_all_data(self, start_year: int = 2010, end_year: int = 2023):
        """Generate all synthetic data"""
        print("Generating synthetic agricultural data...")
        
        self.generate_crop_yield_data(start_year, end_year)
        self.generate_weather_data(start_year, end_year)
        self.generate_soil_data()
        self.generate_agricultural_practices(start_year, end_year)
        
        print("Data generation complete!")
        
        # Display statistics
        stats = self.db.get_table_statistics()
        for table, count in stats.items():
            if table.endswith('_count'):
                print(f"{table}: {count:,} records")


def main():
    """Main function to generate synthetic data"""
    db = AgriculturalDatabase("data/agricultural.db", echo=False)
    generator = SyntheticDataGenerator(db)
    generator.generate_all_data(start_year=2010, end_year=2023)

if __name__ == "__main__":
    main()