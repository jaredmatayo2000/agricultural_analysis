# generate_reports.py
import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

# Create reports directory
Path("reports").mkdir(exist_ok=True)

print("Generating Agricultural Analysis Reports...")
print("="*60)

# Connect to database
conn = sqlite3.connect('data/agricultural.db')

# 1. Load data with consistent types
print("Loading data...")

# Load yield data and ensure year is integer
yield_data = pd.read_sql_query("""
    SELECT year, crop_type, region, yield_kg_per_ha 
    FROM crop_yield_historical
""", conn)
yield_data['year'] = pd.to_numeric(yield_data['year'], errors='coerce').astype('Int64')

# Load weather data and ensure year is integer
weather_data = pd.read_sql_query("""
    SELECT region, strftime('%Y', date) as year, 
           AVG(avg_temperature_celsius) as avg_temp,
           SUM(total_precipitation_mm) as total_precip
    FROM daily_weather
    GROUP BY region, strftime('%Y', date)
""", conn)
weather_data['year'] = pd.to_numeric(weather_data['year'], errors='coerce').astype('Int64')

# Load soil data
soil_data = pd.read_sql_query("""
    SELECT region, ph_level, nitrogen_mg_kg, organic_matter_percent
    FROM soil_characteristics
""", conn)

# 2. Create Yield Trends Chart
print("Creating yield trends chart...")
plt.figure(figsize=(12, 6))
for crop in yield_data['crop_type'].unique():
    crop_df = yield_data[yield_data['crop_type'] == crop]
    yearly_avg = crop_df.groupby('year')['yield_kg_per_ha'].mean()
    plt.plot(yearly_avg.index.astype(int), yearly_avg.values, 'o-', label=crop, linewidth=2, markersize=8)

plt.xlabel('Year', fontsize=12)
plt.ylabel('Yield (kg/ha)', fontsize=12)
plt.title('Crop Yield Trends (2010-2023)', fontsize=14, fontweight='bold')
plt.legend()
plt.grid(True, alpha=0.3)
plt.savefig('reports/yield_trends.png', dpi=150, bbox_inches='tight')
plt.close()
print("  -> Saved: reports/yield_trends.png")

# 3. Create Regional Comparison Chart
print("Creating regional comparison chart...")
regional_data = yield_data.groupby('region')['yield_kg_per_ha'].mean().sort_values(ascending=False)

plt.figure(figsize=(10, 6))
colors = ['#2ecc71', '#3498db', '#f39c12', '#e74c3c', '#9b59b6']
bars = plt.bar(regional_data.index, regional_data.values, color=colors[:len(regional_data)])
plt.xlabel('Region', fontsize=12)
plt.ylabel('Average Yield (kg/ha)', fontsize=12)
plt.title('Regional Yield Comparison', fontsize=14, fontweight='bold')
plt.xticks(rotation=45)
plt.grid(True, alpha=0.3, axis='y')

# Add value labels on bars
for bar, value in zip(bars, regional_data.values):
    plt.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 50,
             f'{value:.0f}', ha='center', va='bottom', fontsize=10)

plt.tight_layout()
plt.savefig('reports/regional_comparison.png', dpi=150, bbox_inches='tight')
plt.close()
print("  -> Saved: reports/regional_comparison.png")

# 4. Create Climate Impact Scatter Plot
print("Creating climate impact chart...")

# Merge data with consistent types
# Ensure both dataframes have the same year type before merging
yield_data_for_merge = yield_data.copy()
weather_data_for_merge = weather_data.copy()

# Make sure year columns are the same type (convert to int for merging)
yield_data_for_merge['year'] = yield_data_for_merge['year'].astype(int)
weather_data_for_merge['year'] = weather_data_for_merge['year'].astype(int)

# Now merge
merged_data = yield_data_for_merge.merge(weather_data_for_merge, on=['region', 'year'])

plt.figure(figsize=(12, 5))

plt.subplot(1, 2, 1)
for crop in merged_data['crop_type'].unique():
    crop_data = merged_data[merged_data['crop_type'] == crop]
    plt.scatter(crop_data['avg_temp'], crop_data['yield_kg_per_ha'], 
               label=crop, alpha=0.6, s=50)
plt.xlabel('Average Temperature (C)', fontsize=11)
plt.ylabel('Yield (kg/ha)', fontsize=11)
plt.title('Temperature vs Yield', fontsize=12)
plt.legend()
plt.grid(True, alpha=0.3)

plt.subplot(1, 2, 2)
for crop in merged_data['crop_type'].unique():
    crop_data = merged_data[merged_data['crop_type'] == crop]
    plt.scatter(crop_data['total_precip'], crop_data['yield_kg_per_ha'], 
               label=crop, alpha=0.6, s=50)
plt.xlabel('Total Precipitation (mm)', fontsize=11)
plt.ylabel('Yield (kg/ha)', fontsize=11)
plt.title('Precipitation vs Yield', fontsize=12)
plt.legend()
plt.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig('reports/climate_impact.png', dpi=150, bbox_inches='tight')
plt.close()
print("  -> Saved: reports/climate_impact.png")

# 5. Create Soil Analysis Chart
print("Creating soil analysis chart...")
soil_yield = yield_data.groupby('region')['yield_kg_per_ha'].mean().reset_index()
soil_merged = soil_yield.merge(soil_data, on='region')

fig, axes = plt.subplots(1, 3, figsize=(15, 5))

# pH vs Yield
axes[0].scatter(soil_merged['ph_level'], soil_merged['yield_kg_per_ha'], 
                s=100, c='green', alpha=0.6)
axes[0].set_xlabel('pH Level', fontsize=11)
axes[0].set_ylabel('Yield (kg/ha)', fontsize=11)
axes[0].set_title('Soil pH vs Yield', fontsize=12)
axes[0].grid(True, alpha=0.3)

# Nitrogen vs Yield
axes[1].scatter(soil_merged['nitrogen_mg_kg'], soil_merged['yield_kg_per_ha'], 
                s=100, c='blue', alpha=0.6)
axes[1].set_xlabel('Nitrogen (mg/kg)', fontsize=11)
axes[1].set_ylabel('Yield (kg/ha)', fontsize=11)
axes[1].set_title('Nitrogen vs Yield', fontsize=12)
axes[1].grid(True, alpha=0.3)

# Organic Matter vs Yield
axes[2].scatter(soil_merged['organic_matter_percent'], soil_merged['yield_kg_per_ha'], 
                s=100, c='red', alpha=0.6)
axes[2].set_xlabel('Organic Matter (%)', fontsize=11)
axes[2].set_ylabel('Yield (kg/ha)', fontsize=11)
axes[2].set_title('Organic Matter vs Yield', fontsize=12)
axes[2].grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig('reports/soil_analysis.png', dpi=150, bbox_inches='tight')
plt.close()
print("  -> Saved: reports/soil_analysis.png")

# 6. Create Heatmap
print("Creating heatmap...")
heatmap_data = yield_data.groupby(['region', 'crop_type'])['yield_kg_per_ha'].mean().unstack()

plt.figure(figsize=(10, 6))
sns.heatmap(heatmap_data, annot=True, fmt='.0f', cmap='YlOrRd', linewidths=1)
plt.title('Yield Heatmap: Region vs Crop Type', fontsize=14, fontweight='bold')
plt.tight_layout()
plt.savefig('reports/heatmap.png', dpi=150, bbox_inches='tight')
plt.close()
print("  -> Saved: reports/heatmap.png")

# 7. Create Summary Report
print("Creating summary report...")
with open('reports/analysis_summary.txt', 'w', encoding='utf-8') as f:
    f.write("="*60 + "\n")
    f.write("AGRICULTURAL ANALYSIS SUMMARY REPORT\n")
    f.write("="*60 + "\n\n")
    
    f.write("DATA OVERVIEW\n")
    f.write("-"*40 + "\n")
    f.write(f"Total yield records: {len(yield_data):,}\n")
    f.write(f"Years covered: {yield_data['year'].min()} - {yield_data['year'].max()}\n")
    f.write(f"Crop types: {', '.join(yield_data['crop_type'].unique())}\n")
    f.write(f"Regions: {', '.join(yield_data['region'].unique())}\n\n")
    
    f.write("YIELD STATISTICS\n")
    f.write("-"*40 + "\n")
    for crop in yield_data['crop_type'].unique():
        crop_data = yield_data[yield_data['crop_type'] == crop]
        f.write(f"\n{crop}:\n")
        f.write(f"  Average yield: {crop_data['yield_kg_per_ha'].mean():.0f} kg/ha\n")
        f.write(f"  Min yield: {crop_data['yield_kg_per_ha'].min():.0f} kg/ha\n")
        f.write(f"  Max yield: {crop_data['yield_kg_per_ha'].max():.0f} kg/ha\n")
        f.write(f"  Std dev: {crop_data['yield_kg_per_ha'].std():.0f} kg/ha\n")
    
    f.write("\nREGIONAL PERFORMANCE\n")
    f.write("-"*40 + "\n")
    for region in regional_data.index:
        f.write(f"{region}: {regional_data[region]:.0f} kg/ha\n")
    
    f.write("\nSOIL CHARACTERISTICS\n")
    f.write("-"*40 + "\n")
    for _, row in soil_merged.iterrows():
        f.write(f"\n{row['region']}:\n")
        f.write(f"  pH: {row['ph_level']:.1f}\n")
        f.write(f"  Nitrogen: {row['nitrogen_mg_kg']:.0f} mg/kg\n")
        f.write(f"  Organic Matter: {row['organic_matter_percent']:.1f}%\n")
        f.write(f"  Yield: {row['yield_kg_per_ha']:.0f} kg/ha\n")

print("  -> Saved: reports/analysis_summary.txt")

conn.close()

print("\n" + "="*60)
print("REPORT GENERATION COMPLETE!")
print("="*60)
print("\nGenerated files:")
print("  - reports/yield_trends.png")
print("  - reports/regional_comparison.png")
print("  - reports/climate_impact.png")
print("  - reports/soil_analysis.png")
print("  - reports/heatmap.png")
print("  - reports/analysis_summary.txt")
print("\nTo view reports:")
print("  - Open reports folder: explorer reports")
print("  - View summary: type reports\\analysis_summary.txt")
print("  - Open images: start reports\\yield_trends.png")