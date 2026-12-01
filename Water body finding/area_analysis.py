
import geopandas as gpd
import pandas as pd
from pathlib import Path

# Input and output paths
input_file = "outputs/water_bodies.gpkg"
output_folder = Path("outputs")
output_folder.mkdir(exist_ok=True)

# Read water body polygons
gdf = gpd.read_file(input_file)

if gdf.empty:
    raise ValueError("No water body polygons found!")

# Reproject to a suitable projected CRS
projected_crs = gdf.estimate_utm_crs()

if projected_crs is None:
    raise ValueError("Could not determine a suitable projected CRS.")

gdf = gdf.to_crs(projected_crs)

# Calculate area
gdf["area_m2"] = gdf.geometry.area
gdf["area_hectares"] = gdf["area_m2"] / 10000
gdf["area_km2"] = gdf["area_m2"] / 1000000

# Calculate statistics
total_area = gdf["area_hectares"].sum()
average_area = gdf["area_hectares"].mean()
largest_area = gdf["area_hectares"].max()
smallest_area = gdf["area_hectares"].min()

# Create statistics table
statistics = pd.DataFrame({
    "Metric": [
        "Number of water bodies",
        "Total water area (hectares)",
        "Average water body area (hectares)",
        "Largest water body (hectares)",
        "Smallest water body (hectares)"
    ],
    "Value": [
        len(gdf),
        total_area,
        average_area,
        largest_area,
        smallest_area
    ]
})

# Save detailed area table
gdf.to_csv(
    output_folder / "water_body_area_details.csv",
    index=False
)

# Save summary statistics
statistics.to_csv(
    output_folder / "water_body_statistics.csv",
    index=False
)

print("\nWATER BODY AREA ANALYSIS")
print(statistics.to_string(index=False))

print("\nFiles saved successfully!")
