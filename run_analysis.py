# run_analysis.py
#!/usr/bin/env python
"""
Quick start script for agricultural data analysis
Run this to set up and execute the complete analysis pipeline
"""

import sys
import subprocess
from pathlib import Path

def install_requirements():
    """Install required packages"""
    print("Installing requirements...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-r", "requirements.txt"])

def setup_database():
    """Initialize database and load sample data"""
    print("Setting up database...")
    from src.database import AgriculturalDatabase
    from scripts.generate_synthetic_data import SyntheticDataGenerator
    
    db = AgriculturalDatabase("data/agricultural.db")
    generator = SyntheticDataGenerator(db)
    generator.generate_all_data(start_year=2010, end_year=2023)
    print("Database setup complete!")

def run_analysis():
    """Run the main analysis pipeline"""
    print("Running analysis...")
    from main import main
    results = main()
    print("Analysis complete!")
    return results

def main():
    """Main execution function"""
    print("=" * 60)
    print("Agricultural Data Analysis Pipeline")
    print("=" * 60)
    
    # Check if requirements are installed
    try:
        import pandas
        import sklearn
    except ImportError:
        install_requirements()
    
    # Setup database if needed
    if not Path("data/agricultural.db").exists():
        setup_database()
    
    # Run analysis
    results = run_analysis()
    
    print("\n" + "=" * 60)
    print("Analysis Results Summary:")
    print("=" * 60)
    print(f"Total samples analyzed: {results['data_summary']['total_samples']}")
    print(f"Best predictive model: {results['predictive_models']['best_model']}")
    print(f"Annual yield trend: {results['trend_analysis']['linear_trend']['annual_change_kg_per_ha']:.2f} kg/ha/year")
    print(f"\nCheck the following directories for outputs:")
    print("  - results/: JSON files with analysis results")
    print("  - reports/: Visualizations and interactive dashboard")
    print("  - data/processed/: Processed datasets")
    print("  - data/agricultural.db: SQLite database")

if __name__ == "__main__":
    main()