# src/visualization.py
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
from pathlib import Path

class AgriculturalVisualization:
    """Visualization tools for agricultural data analysis"""
    
    def __init__(self, style='seaborn-v0_8-darkgrid'):
        plt.style.use(style)
        sns.set_palette("husl")
        
    def create_comprehensive_report(self, df, results, output_dir):
        """Generate comprehensive visualization report"""
        
        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True)
        
        # 1. Yield trends over time
        self.plot_yield_trends(df, output_path / 'yield_trends.png')
        
        # 2. Climate impact heatmap
        self.plot_climate_impact(df, output_path / 'climate_impact.png')
        
        # 3. Regional comparison
        self.plot_regional_comparison(df, output_path / 'regional_comparison.png')
        
        # 4. Soil properties analysis
        self.plot_soil_analysis(df, results, output_path / 'soil_analysis.png')
        
        # 5. Forecast visualization
        self.plot_forecast(df, results.get('forecast'), output_path / 'forecast.png')
        
        # 6. Interactive dashboard
        self.create_interactive_dashboard(df, results, output_path / 'dashboard.html')
        
    def plot_yield_trends(self, df, save_path):
        """Plot yield trends over time"""
        
        fig, axes = plt.subplots(2, 2, figsize=(14, 10))
        
        # Overall trend
        yearly_avg = df.groupby('year')['avg_yield'].mean()
        axes[0, 0].plot(yearly_avg.index, yearly_avg.values, 'o-', linewidth=2, markersize=8)
        axes[0, 0].set_title('Overall Yield Trend', fontsize=14, fontweight='bold')
        axes[0, 0].set_xlabel('Year')
        axes[0, 0].set_ylabel('Yield (kg/ha)')
        axes[0, 0].grid(True, alpha=0.3)
        
        # Trends by crop type
        for crop in df['crop_type'].unique():
            crop_data = df[df['crop_type'] == crop].groupby('year')['avg_yield'].mean()
            axes[0, 1].plot(crop_data.index, crop_data.values, 'o-', label=crop, linewidth=2)
        axes[0, 1].set_title('Yield Trends by Crop Type', fontsize=14, fontweight='bold')
        axes[0, 1].set_xlabel('Year')
        axes[0, 1].set_ylabel('Yield (kg/ha)')
        axes[0, 1].legend()
        axes[0, 1].grid(True, alpha=0.3)
        
        # Year-over-year changes
        yoy_changes = yearly_avg.pct_change() * 100
        colors = ['red' if x < 0 else 'green' for x in yoy_changes[1:]]
        axes[1, 0].bar(yoy_changes.index[1:], yoy_changes[1:], color=colors, alpha=0.7)
        axes[1, 0].set_title('Year-over-Year Yield Changes', fontsize=14, fontweight='bold')
        axes[1, 0].set_xlabel('Year')
        axes[1, 0].set_ylabel('Change (%)')
        axes[1, 0].axhline(y=0, color='black', linestyle='-', linewidth=0.5)
        axes[1, 0].grid(True, alpha=0.3)
        
        # Trend decomposition components
        if 'forecast' in results and results['forecast'].get('decomposition'):
            decomp = results['forecast']['decomposition']
            axes[1, 1].plot(decomp['trend'], label='Trend', linewidth=2)
            axes[1, 1].plot(decomp['seasonal'], label='Seasonal', linewidth=2)
            axes[1, 1].plot(decomp['residual'], label='Residual', linewidth=2, alpha=0.7)
            axes[1, 1].set_title('Time Series Decomposition', fontsize=14, fontweight='bold')
            axes[1, 1].set_xlabel('Time')
            axes[1, 1].set_ylabel('Value')
            axes[1, 1].legend()
            axes[1, 1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        plt.close()
    
    def plot_climate_impact(self, df, save_path):
        """Plot climate impact analysis"""
        
        fig, axes = plt.subplots(2, 3, figsize=(15, 10))
        
        climate_vars = ['temperature', 'precipitation', 'humidity', 
                       'soil_moisture', 'solar_radiation']
        
        for idx, var in enumerate(climate_vars):
            if var in df.columns:
                row, col = idx // 3, idx % 3
                
                # Scatter plot with trend line
                axes[row, col].scatter(df[var], df['avg_yield'], alpha=0.6, s=30)
                
                # Add trend line
                z = np.polyfit(df[var], df['avg_yield'], 1)
                p = np.poly1d(z)
                axes[row, col].plot(df[var].sort_values(), 
                                   p(df[var].sort_values()), 
                                   'r-', linewidth=2)
                
                axes[row, col].set_xlabel(var.replace('_', ' ').title())
                axes[row, col].set_ylabel('Yield (kg/ha)')
                axes[row, col].set_title(f'{var.replace("_", " ").title()} vs Yield')
                axes[row, col].grid(True, alpha=0.3)
        
        # Correlation heatmap in the last subplot
        corr_vars = climate_vars + ['avg_yield']
        corr_data = df[corr_vars].corr()
        
        sns.heatmap(corr_data, annot=True, fmt='.2f', cmap='coolwarm', 
                   center=0, ax=axes[1, 2], cbar_kws={'label': 'Correlation'})
        axes[1, 2].set_title('Correlation Matrix', fontsize=12, fontweight='bold')
        
        plt.suptitle('Climate Impact on Crop Yields', fontsize=16, fontweight='bold', y=1.02)
        plt.tight_layout()
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        plt.close()
    
    def plot_regional_comparison(self, df, save_path):
        """Plot regional comparisons"""
        
        fig, axes = plt.subplots(1, 3, figsize=(15, 5))
        
        # Box plot of yields by region
        df.boxplot(column='avg_yield', by='region', ax=axes[0])
        axes[0].set_title('Yield Distribution by Region')
        axes[0].set_xlabel('Region')
        axes[0].set_ylabel('Yield (kg/ha)')
        axes[0].tick_params(axis='x', rotation=45)
        
        # Regional yield trends
        for region in df['region'].unique():
            region_data = df[df['region'] == region].groupby('year')['avg_yield'].mean()
            axes[1].plot(region_data.index, region_data.values, 'o-', label=region, linewidth=2)
        axes[1].set_title('Yield Trends by Region')
        axes[1].set_xlabel('Year')
        axes[1].set_ylabel('Yield (kg/ha)')
        axes[1].legend()
        axes[1].grid(True, alpha=0.3)
        
        # Heatmap of regional performance
        regional_pivot = df.pivot_table(values='avg_yield', 
                                        index='year', 
                                        columns='region', 
                                        aggfunc='mean')
        im = axes[2].imshow(regional_pivot.values.T, aspect='auto', cmap='YlOrRd')
        axes[2].set_xticks(range(len(regional_pivot.index)))
        axes[2].set_xticklabels(regional_pivot.index, rotation=45)
        axes[2].set_yticks(range(len(regional_pivot.columns)))
        axes[2].set_yticklabels(regional_pivot.columns)
        axes[2].set_title('Regional Performance Heatmap')
        axes[2].set_xlabel('Year')
        axes[2].set_ylabel('Region')
        plt.colorbar(im, ax=axes[2], label='Yield (kg/ha)')
        
        plt.tight_layout()
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        plt.close()
    
    def plot_soil_analysis(self, df, results, save_path):
        """Plot soil properties analysis"""
        
        fig, axes = plt.subplots(2, 3, figsize=(15, 10))
        
        soil_vars = ['ph', 'nitrogen', 'phosphorus', 'potassium', 'organic_matter']
        
        for idx, var in enumerate(soil_vars):
            if var in df.columns:
                row, col = idx // 3, idx % 3
                
                # Scatter plot with quadratic fit if available
                axes[row, col].scatter(df[var], df['avg_yield'], alpha=0.6, s=30)
                
                if var in results.get('soil_relationships', {}):
                    coeffs = results['soil_relationships'][var].get('quadratic_coefficients')
                    if coeffs:
                        x_range = np.linspace(df[var].min(), df[var].max(), 100)
                        y_fit = coeffs['a'] * x_range**2 + coeffs['b'] * x_range + coeffs['c']
                        axes[row, col].plot(x_range, y_fit, 'r-', linewidth=2, label='Quadratic fit')
                        
                        optimal = results['soil_relationships'][var].get('optimal_level')
                        if optimal:
                            axes[row, col].axvline(x=optimal, color='g', linestyle='--', 
                                                  label=f'Optimal: {optimal:.1f}')
                
                axes[row, col].set_xlabel(var.replace('_', ' ').title())
                axes[row, col].set_ylabel('Yield (kg/ha)')
                axes[row, col].set_title(f'{var.replace("_", " ").title()} vs Yield')
                axes[row, col].grid(True, alpha=0.3)
                axes[row, col].legend()
        
        # Soil quality index
        if 'soil_quality_index' in df.columns:
            axes[1, 2].scatter(df['soil_quality_index'], df['avg_yield'], alpha=0.6, s=30)
            z = np.polyfit(df['soil_quality_index'], df['avg_yield'], 1)
            p = np.poly1d(z)
            axes[1, 2].plot(df['soil_quality_index'].sort_values(), 
                           p(df['soil_quality_index'].sort_values()), 
                           'r-', linewidth=2)
            axes[1, 2].set_xlabel('Soil Quality Index')
            axes[1, 2].set_ylabel('Yield (kg/ha)')
            axes[1, 2].set_title('Soil Quality Index vs Yield')
            axes[1, 2].grid(True, alpha=0.3)
        
        plt.suptitle('Soil Properties Analysis', fontsize=16, fontweight='bold', y=1.02)
        plt.tight_layout()
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        plt.close()
    
    def plot_forecast(self, df, forecast_results, save_path):
        """Plot yield forecasts"""
        
        if not forecast_results or 'forecast' not in forecast_results:
            return
        
        fig, ax = plt.subplots(figsize=(12, 6))
        
        # Historical data
        historical = df.groupby('year')['avg_yield'].mean()
        ax.plot(historical.index, historical.values, 'o-', linewidth=2, 
               markersize=8, label='Historical', color='blue')
        
        # Forecast
        forecast = forecast_results['forecast']
        years = forecast['years']
        values = forecast['values']
        lower_ci = forecast['lower_ci']
        upper_ci = forecast['upper_ci']
        
        ax.plot(years, values, 'o-', linewidth=2, markersize=8, 
               label='Forecast', color='red')
        ax.fill_between(years, lower_ci, upper_ci, alpha=0.2, color='red', 
                       label='95% Confidence Interval')
        
        # Add trend line
        all_years = list(historical.index) + years
        all_values = list(historical.values) + values
        z = np.polyfit(all_years, all_values, 1)
        p = np.poly1d(z)
        ax.plot(all_years, p(all_years), 'g--', linewidth=1.5, 
               label=f'Trend (slope: {z[0]:.1f} kg/ha/year)')
        
        ax.set_xlabel('Year', fontsize=12)
        ax.set_ylabel('Yield (kg/ha)', fontsize=12)
        ax.set_title('Crop Yield Forecast', fontsize=14, fontweight='bold')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(save_path, dpi=300, bbox_inches='tight')
        plt.close()
    
    def create_interactive_dashboard(self, df, results, save_path):
        """Create interactive Plotly dashboard"""
        
        # Create subplots
        fig = make_subplots(
            rows=3, cols=2,
            subplot_titles=('Yield Trends', 'Climate Impact', 
                           'Regional Performance', 'Soil Analysis',
                           'Forecast', 'Feature Importance'),
            specs=[[{'type': 'scatter'}, {'type': 'heatmap'}],
                   [{'type': 'box'}, {'type': 'scatter'}],
                   [{'type': 'scatter'}, {'type': 'bar'}]]
        )
        
        # 1. Yield trends
        yearly_avg = df.groupby('year')['avg_yield'].mean()
        fig.add_trace(
            go.Scatter(x=yearly_avg.index, y=yearly_avg.values,
                      mode='lines+markers', name='Historical Yield',
                      line=dict(color='blue', width=2)),
            row=1, col=1
        )
        
        # 2. Climate impact heatmap
        climate_vars = ['temperature', 'precipitation', 'humidity', 'soil_moisture']
        corr_data = df[climate_vars + ['avg_yield']].corr()
        fig.add_trace(
            go.Heatmap(z=corr_data.values, x=corr_data.columns, y=corr_data.columns,
                      colorscale='RdBu', zmid=0),
            row=1, col=2
        )
        
        # 3. Regional performance
        fig.add_trace(
            go.Box(x=df['region'], y=df['avg_yield'], name='Yield by Region',
                  boxmean='sd'),
            row=2, col=1
        )
        
        # 4. Soil analysis
        if 'soil_quality_index' in df.columns:
            fig.add_trace(
                go.Scatter(x=df['soil_quality_index'], y=df['avg_yield'],
                          mode='markers', name='Soil Quality',
                          marker=dict(size=8, opacity=0.6)),
                row=2, col=2
            )
        
        # 5. Forecast
        if results.get('forecast', {}).get('forecast'):
            forecast = results['forecast']['forecast']
            fig.add_trace(
                go.Scatter(x=forecast['years'], y=forecast['values'],
                          mode='lines+markers', name='Forecast',
                          line=dict(color='red', width=2, dash='dash')),
                row=3, col=1
            )
            
            # Add confidence interval
            fig.add_trace(
                go.Scatter(x=forecast['years'] + forecast['years'][::-1],
                          y=forecast['upper_ci'] + forecast['lower_ci'][::-1],
                          fill='toself', fillcolor='rgba(255,0,0,0.2)',
                          line=dict(color='rgba(255,255,255,0)'),
                          name='Confidence Interval'),
                row=3, col=1
            )
        
        # 6. Feature importance from best model
        if results.get('predictive_models', {}).get('best_model'):
            best_model = results['predictive_models'][results['predictive_models']['best_model']]
            if best_model.get('feature_importance'):
                features = list(best_model['feature_importance'].keys())
                importance = list(best_model['feature_importance'].values())
                
                fig.add_trace(
                    go.Bar(x=features[:10], y=importance[:10], name='Feature Importance'),
                    row=3, col=2
                )
        
        # Update layout
        fig.update_layout(
            height=900,
            showlegend=True,
            title_text="Agricultural Data Analytics Dashboard",
            title_font_size=20
        )
        
        # Save as HTML
        fig.write_html(save_path)