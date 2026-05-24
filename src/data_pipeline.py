# src/data_pipeline.py
import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
from sklearn.preprocessing import StandardScaler, RobustScaler
from sklearn.impute import KNNImputer
from datetime import datetime
import logging
from tqdm import tqdm
import joblib
from pathlib import Path
from .database import AgriculturalDatabase

logger = logging.getLogger(__name__)

class AgriculturalDataPipeline:
    """ETL pipeline for agricultural data processing using SQLite"""
    
    def __init__(self, database: AgriculturalDatabase, config: Dict):
        self.db = database
        self.config = config
        self.scalers = {}
        self.imputers = {}
        
    def extract_data(self, 
                    start_year: int = 2010, 
                    end_year: int = 2023,
                    crop_types: Optional[List[str]] = None) -> pd.DataFrame:
        """Extract data from SQLite database"""
        
        logger.info("Extracting crop yield data...")
        yield_data = self.db.get_crop_yield_data(start_year, end_year, crop_types)
        
        logger.info("Extracting weather data...")
        start_date = f"{start_year}-01-01"
        end_date = f"{end_year}-12-31"
        weather_data = self.db.get_weather_data(start_date, end_date)
        
        logger.info("Extracting soil data...")
        soil_data = self.db.get_soil_data()
        
        logger.info("Extracting agricultural practices...")
        practices_data = self.db.get_agricultural_practices()
        
        return self._merge_datasets(yield_data, weather_data, soil_data, practices_data)
    
    def _merge_datasets(self, 
                        yield_df: pd.DataFrame, 
                        weather_df: pd.DataFrame, 
                        soil_df: pd.DataFrame,
                        practices_df: pd.DataFrame) -> pd.DataFrame:
        """Merge multiple datasets into a single DataFrame"""
        
        # Make copies to avoid modifying originals
        yield_df = yield_df.copy()
        weather_df = weather_df.copy()
        practices_df = practices_df.copy()
        
        # Fix year column in yield data - convert to integer
        if 'year' in yield_df.columns:
            yield_df['year'] = pd.to_numeric(yield_df['year'], errors='coerce').astype('Int64')
        
        # Process weather data
        if 'date' in weather_df.columns and len(weather_df) > 0:
            weather_df['date'] = pd.to_datetime(weather_df['date'])
            weather_df['year'] = weather_df['date'].dt.year.astype('Int64')
            
            # Aggregate weather data to yearly level
            numeric_cols = ['avg_temperature_celsius', 'total_precipitation_mm', 
                           'avg_humidity_percent', 'avg_soil_moisture_percent',
                           'solar_radiation_mj_m2', 'max_temperature_celsius',
                           'min_temperature_celsius', 'wind_speed_ms']
            
            # Only aggregate columns that exist
            agg_cols = {col: 'mean' for col in numeric_cols if col in weather_df.columns}
            
            if agg_cols:
                weather_agg = weather_df.groupby(['region', 'year']).agg(agg_cols).reset_index()
            else:
                weather_agg = pd.DataFrame()
        else:
            weather_agg = pd.DataFrame()
        
        # Fix practices data
        if len(practices_df) > 0:
            if 'year' in practices_df.columns:
                practices_df['year'] = pd.to_numeric(practices_df['year'], errors='coerce').astype('Int64')
            if 'crop_type' in practices_df.columns:
                practices_df['crop_type'] = practices_df['crop_type'].astype(str)
        
        # Ensure consistent types before merging
        if len(weather_agg) > 0 and 'year' in weather_agg.columns:
            weather_agg['year'] = weather_agg['year'].astype('Int64')
        
        # Start with yield data
        merged = yield_df.copy()
        
        # Merge weather data
        if len(weather_agg) > 0:
            # Ensure both have same year type
            if 'year' in merged.columns:
                merged['year'] = merged['year'].astype('Int64')
            
            # Perform merge
            merged = merged.merge(weather_agg, on=['region', 'year'], how='left')
        
        # Merge soil data (no year, just region)
        if len(soil_df) > 0:
            merged = merged.merge(soil_df, on=['region'], how='left')
        
        # Merge practices data
        if len(practices_df) > 0:
            # Ensure crop_type is string in both
            if 'crop_type' in merged.columns:
                merged['crop_type'] = merged['crop_type'].astype(str)
            if 'crop_type' in practices_df.columns:
                practices_df['crop_type'] = practices_df['crop_type'].astype(str)
            
            # Perform merge
            merged = merged.merge(practices_df, on=['region', 'year', 'crop_type'], how='left')
        
        # Rename yield column for consistency
        if 'yield_kg_per_ha' in merged.columns:
            merged.rename(columns={'yield_kg_per_ha': 'avg_yield'}, inplace=True)
        
        # Drop duplicate columns if any
        merged = merged.loc[:, ~merged.columns.duplicated()]
        
        logger.info(f"Merged dataset shape: {merged.shape}")
        logger.info(f"Merged columns: {list(merged.columns)}")
        
        return merged
    
    def transform_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """Clean and transform the data"""
        
        logger.info("Starting data transformation...")
        df_clean = df.copy()
        
        # Remove duplicates
        df_clean = df_clean.drop_duplicates()
        
        # Separate numeric and non-numeric columns
        numeric_cols = df_clean.select_dtypes(include=[np.number]).columns
        non_numeric_cols = df_clean.select_dtypes(exclude=[np.number]).columns
        
        logger.info(f"Numeric columns: {len(numeric_cols)}")
        logger.info(f"Non-numeric columns: {list(non_numeric_cols)}")
        
        # Handle missing values only on numeric columns
        if len(numeric_cols) > 0:
            df_clean = self._handle_missing_values(df_clean, numeric_cols)
        
        # Remove outliers using IQR method on numeric columns
        if len(numeric_cols) > 0:
            df_clean = self._remove_outliers(df_clean, numeric_cols)
        
        # Feature engineering
        df_clean = self._create_features(df_clean, numeric_cols)
        
        # Encode categorical variables (excluding date/time columns)
        categorical_cols = [col for col in non_numeric_cols if col not in ['harvest_date', 'date', 'sampling_date', 'created_at', 'created_at_x', 'created_at_y']]
        if len(categorical_cols) > 0:
            df_clean = self._encode_categorical(df_clean, categorical_cols)
        
        # Scale numerical features
        df_clean, self.scalers = self._scale_features(df_clean)
        
        logger.info(f"Transformation complete. Final shape: {df_clean.shape}")
        return df_clean
    
    def _handle_missing_values(self, df: pd.DataFrame, numeric_cols: List[str]) -> pd.DataFrame:
        """Handle missing values using KNN imputation"""
        
        df_numeric = df[numeric_cols].copy()
        
        # Check if there are any missing values
        if df_numeric.isnull().any().any():
            # Use KNN imputer for numeric columns
            imputer = KNNImputer(n_neighbors=5)
            imputed_values = imputer.fit_transform(df_numeric)
            df[numeric_cols] = imputed_values
            self.imputers['knn'] = imputer
            
            # Fill any remaining missing values with median
            for col in numeric_cols:
                if df[col].isnull().any():
                    median_val = df[col].median()
                    df[col].fillna(median_val, inplace=True)
        
        return df
    
    def _remove_outliers(self, df: pd.DataFrame, numeric_cols: List[str], threshold: float = 3) -> pd.DataFrame:
        """Remove outliers using z-score method"""
        
        # Only use numeric columns that exist
        valid_numeric_cols = [col for col in numeric_cols if col in df.columns]
        
        if len(valid_numeric_cols) > 0 and len(df) > 0:
            # Handle columns with zero standard deviation
            stds = df[valid_numeric_cols].std()
            valid_cols = [col for col in valid_numeric_cols if stds[col] > 0]
            
            if len(valid_cols) > 0:
                z_scores = np.abs((df[valid_cols] - df[valid_cols].mean()) / df[valid_cols].std())
                outliers_before = len(df)
                # Keep rows where all numeric columns have z-score < threshold
                mask = (z_scores < threshold).all(axis=1)
                df = df[mask]
                logger.info(f"Removed {outliers_before - len(df)} outliers")
        
        return df
    
    def _create_features(self, df: pd.DataFrame, numeric_cols: List[str]) -> pd.DataFrame:
        """Create additional features for modeling"""
        
        # Climate indices
        if 'avg_temperature_celsius' in df.columns and 'total_precipitation_mm' in df.columns:
            df['temp_precip_interaction'] = df['avg_temperature_celsius'] * df['total_precipitation_mm']
        
        # Growing degree days (simplified)
        if 'avg_temperature_celsius' in df.columns:
            df['gdd'] = np.maximum(df['avg_temperature_celsius'] - 10, 0)  # Base temp 10°C
        
        # Water availability index
        if 'total_precipitation_mm' in df.columns and 'avg_soil_moisture_percent' in df.columns:
            df['water_availability'] = df['total_precipitation_mm'] + df['avg_soil_moisture_percent']
        
        # Temperature range
        if 'max_temperature_celsius' in df.columns and 'min_temperature_celsius' in df.columns:
            df['temperature_range'] = df['max_temperature_celsius'] - df['min_temperature_celsius']
        
        # Nutrient ratios
        if all(col in df.columns for col in ['nitrogen_mg_kg', 'phosphorus_mg_kg', 'potassium_mg_kg']):
            df['np_ratio'] = df['nitrogen_mg_kg'] / (df['phosphorus_mg_kg'] + 1)
            df['pk_ratio'] = df['phosphorus_mg_kg'] / (df['potassium_mg_kg'] + 1)
        
        # Fertilizer efficiency
        if 'fertilizer_n_kg_ha' in df.columns and 'avg_yield' in df.columns:
            df['n_efficiency'] = df['avg_yield'] / (df['fertilizer_n_kg_ha'] + 1)
        
        # Soil quality index (simplified)
        soil_components = ['ph_level', 'nitrogen_mg_kg', 'phosphorus_mg_kg', 
                          'potassium_mg_kg', 'organic_matter_percent']
        existing_components = [col for col in soil_components if col in df.columns]
        
        if len(existing_components) == len(soil_components):
            # Normalize each component
            ph_score = 1 - np.abs(df['ph_level'] - 6.5) / 3.5
            n_score = df['nitrogen_mg_kg'] / df['nitrogen_mg_kg'].max()
            p_score = df['phosphorus_mg_kg'] / df['phosphorus_mg_kg'].max()
            k_score = df['potassium_mg_kg'] / df['potassium_mg_kg'].max()
            om_score = df['organic_matter_percent'] / df['organic_matter_percent'].max()
            
            df['soil_quality_index'] = (
                ph_score * 0.3 +
                n_score * 0.2 +
                p_score * 0.2 +
                k_score * 0.15 +
                om_score * 0.15
            )
        
        # Convert boolean flags to numeric
        if 'irrigation_used' in df.columns:
            df['irrigation_flag'] = df['irrigation_used'].astype(int)
            df.drop('irrigation_used', axis=1, inplace=True)
        
        if 'pesticide_used' in df.columns:
            df['pesticide_flag'] = df['pesticide_used'].astype(int)
            df.drop('pesticide_used', axis=1, inplace=True)
        
        return df
    
    def _encode_categorical(self, df: pd.DataFrame, categorical_cols: List[str]) -> pd.DataFrame:
        """Encode categorical variables"""
        
        for col in categorical_cols:
            if col not in df.columns:
                continue
                
            # Skip if the column is empty or has too many unique values
            if df[col].nunique() == 0:
                df.drop(col, axis=1, inplace=True)
                continue
                
            # Frequency encoding for high cardinality
            if df[col].nunique() > 10:
                freq_encoding = df[col].value_counts(normalize=True).to_dict()
                df[f'{col}_encoded'] = df[col].map(freq_encoding)
                df.drop(col, axis=1, inplace=True)
            else:
                # One-hot encoding for low cardinality
                dummies = pd.get_dummies(df[col], prefix=col, drop_first=True)
                df = pd.concat([df, dummies], axis=1)
                df.drop(col, axis=1, inplace=True)
        
        return df
    
    def _scale_features(self, df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict]:
        """Scale numerical features"""
        
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        
        # Remove columns that are all zeros or constant
        valid_numeric_cols = []
        for col in numeric_cols:
            if df[col].std() > 0:  # Only scale columns with variation
                valid_numeric_cols.append(col)
        
        if len(valid_numeric_cols) > 0:
            scaler = RobustScaler()  # Robust to outliers
            df_scaled = df.copy()
            df_scaled[valid_numeric_cols] = scaler.fit_transform(df[valid_numeric_cols])
            scalers = {'robust_scaler': scaler}
        else:
            df_scaled = df.copy()
            scalers = {}
        
        return df_scaled, scalers
    
    def load_data(self, df: pd.DataFrame, output_path: str) -> None:
        """Save processed data to disk"""
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Create output directory if it doesn't exist
        Path(output_path).mkdir(parents=True, exist_ok=True)
        
        # Save as CSV (most compatible)
        csv_path = f"{output_path}/processed_agricultural_data_{timestamp}.csv"
        df.to_csv(csv_path, index=False)
        logger.info(f"Data saved to {csv_path}")
        
        # Try to save as Parquet if pyarrow is available
        try:
            parquet_path = f"{output_path}/processed_agricultural_data_{timestamp}.parquet"
            df.to_parquet(parquet_path, index=False)
            logger.info(f"Parquet file saved to {parquet_path}")
        except ImportError:
            logger.info("PyArrow not installed. Skipping parquet format.")
        except Exception as e:
            logger.warning(f"Could not save parquet file: {e}")
        
        # Save scalers and imputers
        if self.scalers:
            joblib.dump(self.scalers, f"{output_path}/scalers_{timestamp}.pkl")
        if self.imputers:
            joblib.dump(self.imputers, f"{output_path}/imputers_{timestamp}.pkl")