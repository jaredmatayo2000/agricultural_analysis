# main.py
import yaml
import pandas as pd
import logging
import numpy as np
from pathlib import Path
from src.database import AgriculturalDatabase
from src.data_pipeline import AgriculturalDataPipeline
from src.statistical_models import AgriculturalStatisticalModels
import json
from datetime import datetime

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def check_and_load_sample_data(db, config):
    """Check if database has data, load sample if empty"""
    stats = db.get_table_statistics()
    
    if stats.get('crop_yield_historical_count', 0) == 0:
        logger.info("Database is empty. Loading sample data...")
        from scripts.generate_synthetic_data import SyntheticDataGenerator
        generator = SyntheticDataGenerator(db)
        
        start_year = config.get('synthetic_data', {}).get('start_year', 2010)
        end_year = start_year + config.get('synthetic_data', {}).get('n_years', 13)
        
        generator.generate_all_data(start_year=start_year, end_year=end_year)
        logger.info("Sample data loaded successfully")
    else:
        logger.info(f"Database already contains data: {stats}")

def convert_to_serializable(obj):
    """Convert non-serializable objects to serializable format"""
    if isinstance(obj, (np.integer, np.int64, np.int32)):
        return int(obj)
    elif isinstance(obj, (np.floating, np.float64, np.float32)):
        return float(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    elif isinstance(obj, pd.Series):
        return obj.to_dict()
    elif isinstance(obj, pd.DataFrame):
        return obj.to_dict('records')
    elif isinstance(obj, pd.Timestamp):
        return str(obj)
    elif hasattr(obj, '__dict__') and not isinstance(obj, (str, int, float, bool, list, dict)):
        return str(obj)
    elif isinstance(obj, (set, tuple)):
        return list(obj)
    else:
        return obj

def main():
    # Load configuration
    config_path = Path('config/config.yaml')
    if config_path.exists():
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
    else:
        config = {
            'database': {'path': 'data/agricultural.db', 'echo': False},
            'synthetic_data': {'start_year': 2010, 'n_years': 13}
        }
    
    # Initialize database
    db = AgriculturalDatabase(
        db_path=config['database']['path'],
        echo=config['database'].get('echo', False)
    )
    
    # Load sample data if needed
    check_and_load_sample_data(db, config)
    
    # Initialize pipeline
    pipeline = AgriculturalDataPipeline(db, config)
    
    # Extract data
    logger.info("Starting data extraction...")
    raw_data = pipeline.extract_data(
        start_year=2010,
        end_year=2023,
        crop_types=['Wheat', 'Corn', 'Soybeans']
    )
    
    logger.info(f"Raw data shape: {raw_data.shape}")
    logger.info(f"Raw data columns: {list(raw_data.columns)}")
    
    # Transform data
    logger.info("Transforming data...")
    processed_data = pipeline.transform_data(raw_data)
    
    # Save processed data
    Path("data/processed").mkdir(exist_ok=True)
    pipeline.load_data(processed_data, 'data/processed/')
    
    # Statistical analysis (only if we have numeric data)
    logger.info("Performing statistical analysis...")
    stats_models = AgriculturalStatisticalModels(random_seed=42)
    
    # Check if we have enough numeric columns for analysis
    numeric_cols = processed_data.select_dtypes(include=[np.number]).columns
    logger.info(f"Numeric columns for analysis: {list(numeric_cols)}")
    
    if 'avg_yield' in processed_data.columns and len(numeric_cols) > 1:
        # Yield trend analysis
        try:
            trend_results = stats_models.yield_trend_analysis(processed_data)
            if 'linear_trend' in trend_results:
                logger.info(f"Yield trend: {trend_results['linear_trend']['annual_change_kg_per_ha']:.2f} kg/ha/year")
            else:
                trend_results = {}
        except Exception as e:
            logger.error(f"Trend analysis failed: {e}")
            trend_results = {}
        
        # Climate impact modeling
        try:
            climate_results = stats_models.climate_impact_model(processed_data)
            if climate_results:
                logger.info(f"Climate model R²: {climate_results.get('r_squared_linear', 0):.3f}")
            else:
                climate_results = {}
        except Exception as e:
            logger.error(f"Climate impact modeling failed: {e}")
            climate_results = {}
        
        # Predictive modeling
        try:
            prediction_results = stats_models.predictive_modeling(processed_data)
            if prediction_results:
                logger.info(f"Best predictive model: {prediction_results.get('best_model', 'None')}")
            else:
                prediction_results = {}
        except Exception as e:
            logger.error(f"Predictive modeling failed: {e}")
            prediction_results = {}
    else:
        logger.warning("Insufficient numeric data for statistical analysis")
        trend_results = climate_results = prediction_results = {}
    
    # Save results
    results = {
        'trend_analysis': trend_results,
        'climate_impact': climate_results,
        'predictive_models': prediction_results,
        'data_summary': {
            'total_samples': int(len(processed_data)),
            'numeric_features': list(numeric_cols),
            'date_range': {
                'min_year': int(processed_data['year'].min()) if 'year' in processed_data.columns else None,
                'max_year': int(processed_data['year'].max()) if 'year' in processed_data.columns else None
            }
        }
    }
    
    # Save results to JSON
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    Path("results").mkdir(exist_ok=True)
    
    # Create a clean copy of results without circular references
    clean_results = {}
    
    for key, value in results.items():
        try:
            # Test if the value can be serialized
            json.dumps(value, default=convert_to_serializable)
            clean_results[key] = value
        except (TypeError, ValueError) as e:
            logger.warning(f"Skipping {key} due to serialization issue: {e}")
            # Try to convert complex objects to strings
            try:
                clean_results[key] = str(value)
            except:
                clean_results[key] = f"Error: {e}"
    
    # Save to file
    try:
        with open(f'results/analysis_results_{timestamp}.json', 'w') as f:
            json.dump(clean_results, f, indent=2, default=convert_to_serializable)
        logger.info(f"Results saved to results/analysis_results_{timestamp}.json")
    except Exception as e:
        logger.error(f"Failed to save JSON results: {e}")
        # Fallback: save as text file
        with open(f'results/analysis_results_{timestamp}.txt', 'w') as f:
            f.write(str(clean_results))
        logger.info(f"Results saved as text to results/analysis_results_{timestamp}.txt")
    
    return results

if __name__ == "__main__":
    # Create necessary directories
    for dir_name in ["data/raw", "data/processed", "data/backups", "results", "reports", "notebooks"]:
        Path(dir_name).mkdir(parents=True, exist_ok=True)
    
    # Run main pipeline
    results = main()
    
    print("\n" + "="*60)
    print("✅ ANALYSIS COMPLETE!")
    print("="*60)
    print(f"Total samples analyzed: {results['data_summary']['total_samples']}")
    if 'best_model' in results.get('predictive_models', {}):
        print(f"Best model: {results['predictive_models']['best_model']}")
    if 'linear_trend' in results.get('trend_analysis', {}):
        print(f"Annual yield change: {results['trend_analysis']['linear_trend'].get('annual_change_kg_per_ha', 0):.2f} kg/ha/year")
    print("\n📁 Output files saved to:")
    print("  - results/ - Analysis results (JSON)")
    print("  - data/processed/ - Processed datasets (CSV, Excel, Parquet)")
    print("  - data/agricultural.db - SQLite database")
    print("="*60)