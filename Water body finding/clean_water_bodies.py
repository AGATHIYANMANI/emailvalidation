
import geopandas as gpd

# Read extracted water bodies
gdf = gpd.read_file("outputs/water_bodies.gpkg")

# Project to a suitable CRS for area calculations
projected_crs = gdf.estimate_utm_crs()
gdf = gdf.to_crs(projected_crs)

# Calculate area in hectares
gdf["area_hectares"] = gdf.geometry.area / 10000

print("Original water bodies:", len(gdf))

# Remove polygons smaller than 0.1 hectares
clean_gdf = gdf[
    gdf["area_hectares"] >= 0.1
].copy()

print("Remaining water bodies:", len(clean_gdf))

# Save cleaned water bodies
clean_gdf.to_file(
    "outputs/clean_water_bodies.gpkg",
    driver="GPKG"
)

print("Cleaned water bodies saved successfully!")
