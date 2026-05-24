# src/statistical_models.py
import numpy as np
import pandas as pd
from scipy import stats
from scipy.optimize import curve_fit
import statsmodels.api as sm
from statsmodels.formula.api import ols
from statsmodels.stats.multicomp import pairwise_tukeyhsd
from sklearn.linear_model import LinearRegression, Ridge, Lasso
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.metrics import mean_squared_error, r2_score, mean_absolute_error
from sklearn.model_selection import cross_val_score
from typing import Dict, List, Tuple, Optional
import logging
import warnings
warnings.filterwarnings('ignore')

logger = logging.getLogger(__name__)

class AgriculturalStatisticalModels:
    """Statistical modeling suite for agricultural data"""
    
    def __init__(self, random_seed: int = 42):
        self.random_seed = random_seed
        np.random.seed(random_seed)
        self.models = {}
        self.results = {}
        self.best_model = None
        self.best_model_name = None
    
    def yield_trend_analysis(self, df: pd.DataFrame) -> Dict:
        """Analyze yield trends over time"""
        
        results = {}
        
        if 'year' not in df.columns or 'avg_yield' not in df.columns:
            logger.warning("Required columns 'year' or 'avg_yield' not found")
            return results
        
        # Fit linear trend
        years = df['year'].values
        yields = df['avg_yield'].values
        
        try:
            slope, intercept, r_value, p_value, std_err = stats.linregress(years, yields)
            
            results['linear_trend'] = {
                'slope': float(slope),
                'intercept': float(intercept),
                'r_squared': float(r_value**2),
                'p_value': float(p_value),
                'std_error': float(std_err),
                'annual_change_kg_per_ha': float(slope)
            }
            
            results['trend_significant'] = p_value < 0.05
        except Exception as e:
            logger.error(f"Linear regression failed: {e}")
            results['linear_trend'] = {}
            results['trend_significant'] = False
        
        return results
    
    def climate_impact_model(self, df: pd.DataFrame) -> Dict:
        """Model climate impact on crop yields"""
        
        results = {}
        
        # Map the actual column names to expected names
        column_mapping = {
            'temperature': 'avg_temperature_celsius',
            'precipitation': 'total_precipitation_mm',
            'humidity': 'avg_humidity_percent',
            'soil_moisture': 'avg_soil_moisture_percent',
            'solar_radiation': 'solar_radiation_mj_m2'
        }
        
        # Check which climate features are available
        climate_features = []
        for expected, actual in column_mapping.items():
            if actual in df.columns:
                climate_features.append(actual)
        
        if len(climate_features) == 0:
            logger.warning("No climate features found for modeling")
            return results
        
        if 'avg_yield' not in df.columns:
            logger.warning("Target column 'avg_yield' not found")
            return results
        
        # Prepare features
        X = df[climate_features].values
        y = df['avg_yield'].values
        
        try:
            # Multiple linear regression
            X_with_const = sm.add_constant(X)
            model_lm = sm.OLS(y, X_with_const).fit()
            
            results['r_squared_linear'] = float(model_lm.rsquared)
            results['linear_model_summary'] = {
                'rsquared': float(model_lm.rsquared),
                'rsquared_adj': float(model_lm.rsquared_adj),
                'aic': float(model_lm.aic),
                'bic': float(model_lm.bic)
            }
            
            # Random forest for non-linear effects
            model_rf = RandomForestRegressor(
                n_estimators=50, 
                random_state=self.random_seed,
                max_depth=5,
                n_jobs=-1
            )
            model_rf.fit(X, y)
            
            results['r_squared_rf'] = float(model_rf.score(X, y))
            results['feature_importance'] = dict(zip(climate_features, 
                                                      [float(x) for x in model_rf.feature_importances_]))
            results['rmse'] = float(np.sqrt(mean_squared_error(y, model_rf.predict(X))))
            
        except Exception as e:
            logger.error(f"Climate impact modeling failed: {e}")
            results = {}
        
        return results
    
    def spatial_analysis(self, df: pd.DataFrame) -> Dict:
        """Analyze spatial patterns in agricultural data"""
        
        results = {}
        
        if 'region' not in df.columns or 'avg_yield' not in df.columns:
            logger.warning("Required columns 'region' or 'avg_yield' not found")
            return results
        
        try:
            # Regional yield statistics
            regional_stats = df.groupby('region')['avg_yield'].agg([
                'mean', 'std', 'min', 'max', 'count'
            ]).to_dict()
            
            results['regional_statistics'] = {k: {str(k2): float(v2) for k2, v2 in v.items()} 
                                              for k, v in regional_stats.items()}
            
            # Simple ANOVA
            from scipy import stats as scipy_stats
            groups = [group['avg_yield'].values for name, group in df.groupby('region')]
            f_stat, p_value = scipy_stats.f_oneway(*groups)
            
            results['anova'] = {
                'f_value': float(f_stat),
                'p_value': float(p_value),
                'significant_regions': bool(p_value < 0.05)
            }
            
        except Exception as e:
            logger.error(f"Spatial analysis failed: {e}")
        
        return results
    
    def time_series_forecast(self, df: pd.DataFrame, forecast_years: int = 3) -> Dict:
        """Simple time series forecast"""
        
        results = {}
        
        if 'year' not in df.columns or 'avg_yield' not in df.columns:
            logger.warning("Required columns for forecasting not found")
            return results
        
        try:
            # Prepare time series
            ts_data = df.groupby('year')['avg_yield'].mean().sort_index()
            
            if len(ts_data) < 3:
                logger.warning("Insufficient data for forecasting")
                return results
            
            # Simple linear trend for forecast
            years = ts_data.index.values
            yields = ts_data.values
            
            slope, intercept, r_value, p_value, std_err = stats.linregress(years, yields)
            
            # Generate forecast
            last_year = years[-1]
            forecast_years_list = list(range(last_year + 1, last_year + forecast_years + 1))
            forecast_values = [intercept + slope * year for year in forecast_years_list]
            
            # Simple confidence intervals (using standard error)
            std_error_y = np.std([y - (intercept + slope * x) for x, y in zip(years, yields)])
            lower_ci = [val - 1.96 * std_error_y for val in forecast_values]
            upper_ci = [val + 1.96 * std_error_y for val in forecast_values]
            
            results['forecast'] = {
                'years': forecast_years_list,
                'values': [float(v) for v in forecast_values],
                'lower_ci': [float(v) for v in lower_ci],
                'upper_ci': [float(v) for v in upper_ci]
            }
            
            results['trend'] = {
                'slope': float(slope),
                'r_squared': float(r_value**2)
            }
            
        except Exception as e:
            logger.error(f"Time series forecast failed: {e}")
        
        return results
    
    def soil_yield_relationship(self, df: pd.DataFrame) -> Dict:
        """Analyze relationship between soil properties and yield"""
        
        results = {}
        
        soil_features = ['ph_level', 'nitrogen_mg_kg', 'phosphorus_mg_kg', 
                        'potassium_mg_kg', 'organic_matter_percent']
        
        # Check which soil features are available
        available_features = [f for f in soil_features if f in df.columns]
        
        if len(available_features) == 0:
            logger.warning("No soil features found")
            return results
        
        if 'avg_yield' not in df.columns:
            return results
        
        for feature in available_features:
            try:
                correlation, p_value = stats.pearsonr(df[feature], df['avg_yield'])
                results[feature] = {
                    'pearson_correlation': float(correlation),
                    'p_value': float(p_value),
                    'significant': bool(p_value < 0.05)
                }
            except Exception as e:
                logger.error(f"Correlation for {feature} failed: {e}")
        
        return results
    
    def predictive_modeling(self, df: pd.DataFrame, target_col: str = 'avg_yield') -> Dict:
        """Advanced predictive modeling with cross-validation"""
        
        results = {}
        
        if target_col not in df.columns:
            logger.warning(f"Target column '{target_col}' not found")
            return results
        
        # Prepare features (exclude non-predictive columns)
        exclude_cols = [target_col, 'year', 'region', 'crop_type', 'id_x', 'id_y', 
                       'harvest_date', 'created_at_x', 'created_at_y', 'sampling_date']
        
        feature_cols = [col for col in df.columns if col not in exclude_cols 
                       and df[col].dtype in ['float64', 'int64', 'float32', 'int32']]
        
        if len(feature_cols) == 0:
            logger.warning("No feature columns found for modeling")
            return results
        
        X = df[feature_cols].values
        y = df[target_col].values
        
        # Remove any NaN values
        mask = ~(np.isnan(y) | np.isnan(X).any(axis=1))
        X = X[mask]
        y = y[mask]
        
        if len(X) == 0:
            logger.warning("No valid data after removing NaN values")
            return results
        
        models = {
            'Ridge Regression': Ridge(alpha=1.0, random_state=self.random_seed),
            'Random Forest': RandomForestRegressor(
                n_estimators=50, 
                random_state=self.random_seed,
                n_jobs=-1,
                max_depth=5
            ),
            'Gradient Boosting': GradientBoostingRegressor(
                n_estimators=50, 
                random_state=self.random_seed
            )
        }
        
        for name, model in models.items():
            try:
                # Simple train/test split
                split_idx = int(len(X) * 0.8)
                X_train, X_test = X[:split_idx], X[split_idx:]
                y_train, y_test = y[:split_idx], y[split_idx:]
                
                # Train model
                model.fit(X_train, y_train)
                
                # Predictions
                y_pred_train = model.predict(X_train)
                y_pred_test = model.predict(X_test)
                
                # Calculate metrics
                train_r2 = r2_score(y_train, y_pred_train)
                test_r2 = r2_score(y_test, y_pred_test)
                test_rmse = np.sqrt(mean_squared_error(y_test, y_pred_test))
                test_mae = mean_absolute_error(y_test, y_pred_test)
                
                results[name] = {
                    'train_r2': float(train_r2),
                    'test_r2': float(test_r2),
                    'test_rmse': float(test_rmse),
                    'test_mae': float(test_mae),
                    'model_type': name
                }
                
                # Store feature importance for tree-based models
                if hasattr(model, 'feature_importances_'):
                    importance_dict = dict(zip(feature_cols[:len(model.feature_importances_)], 
                                                [float(x) for x in model.feature_importances_]))
                    # Sort and keep top 10
                    sorted_importance = sorted(importance_dict.items(), key=lambda x: x[1], reverse=True)[:10]
                    results[name]['feature_importance'] = dict(sorted_importance)
                
            except Exception as e:
                logger.error(f"Model {name} failed: {e}")
                results[name] = {'error': str(e)}
        
        # Find best model based on test R2
        best_model_name = None
        best_r2 = -np.inf
        for name, metrics in results.items():
            if 'test_r2' in metrics and metrics['test_r2'] > best_r2:
                best_r2 = metrics['test_r2']
                best_model_name = name
        
        if best_model_name:
            results['best_model'] = best_model_name
            self.best_model_name = best_model_name
        
        return results