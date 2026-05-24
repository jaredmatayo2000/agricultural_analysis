# setup.py
from setuptools import setup, find_packages

setup(
    name="agricultural-analysis",
    version="1.0.0",
    author="Your Name",
    description="Agricultural data analysis with BigQuery and statistical modeling",
    packages=find_packages(),
    install_requires=[
        "google-cloud-bigquery>=3.14.1",
        "pandas>=2.1.0",
        "numpy>=1.24.3",
        "scipy>=1.11.2",
        "scikit-learn>=1.3.0",
        "statsmodels>=0.14.0",
        "matplotlib>=3.7.2",
        "seaborn>=0.12.2",
        "plotly>=5.17.0",
        "pyyaml>=6.0.1",
        "pandas-gbq>=0.19.0",
        "joblib>=1.3.2",
    ],
    python_requires=">=3.8",
)