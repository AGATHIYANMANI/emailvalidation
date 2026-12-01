
import geopandas as gpd
from pathlib import Path

DISTRICT_NAME = "CHENNAI"

# 1. Load district boundaries
print("Step 1: Loading district boundaries...", flush=True)

districts = gpd.read_file(
    "data/boundaries/District_Boundary_2D.shp"
)

study_area = districts[
    (districts["STATE_UT"] == "TAMIL NADU") &
    (districts["DISTRICT"] == DISTRICT_NAME)
].copy()

if study_area.empty:
    raise ValueError("District not found!")

print("Selected district:", DISTRICT_NAME, flush=True)

# 2. Read coordinate system
print("Step 2: Checking coordinate system...", flush=True)

water_path = "outputs/water_bodies.gpkg"

sample = gpd.read_file(water_path, rows=1)

study_area = study_area.to_crs(sample.crs)

study_area["geometry"] = study_area.geometry.make_valid()

# 3. Load only nearby water polygons
print("Step 3: Loading nearby water polygons...", flush=True)

bbox = tuple(study_area.total_bounds)

water = gpd.read_file(
    water_path,
    bbox=bbox
)

print("Nearby polygons:", len(water), flush=True)

if water.empty:
    raise ValueError("No water polygons found near Chennai!")

# 4. Repair only invalid geometries
print("Step 4: Checking invalid geometries...", flush=True)

water = water[
    water.geometry.notna() &
    ~water.geometry.is_empty
].copy()

invalid = ~water.geometry.is_valid

print("Invalid polygons:", invalid.sum(), flush=True)

if invalid.any():
    water.loc[invalid, "geometry"] = (
        water.loc[invalid].geometry.buffer(0)
    )

water = water[~water.geometry.is_empty].copy()

# 5. Clip water bodies
print("Step 5: Clipping water bodies...", flush=True)

clipped = gpd.clip(water, study_area)

clipped = clipped.explode(ignore_index=True)

clipped = clipped[
    clipped.geom_type.isin(["Polygon", "MultiPolygon"])
].copy()

if clipped.empty:
    raise ValueError("No water polygons inside Chennai!")

# 6. Calculate area
print("Step 6: Calculating areas...", flush=True)

clipped = clipped.to_crs(
    clipped.estimate_utm_crs()
)

clipped["area_m2"] = clipped.geometry.area

clipped["area_hectares"] = (
    clipped["area_m2"] / 10000
)

# 7. Filter small polygons
print("Step 7: Filtering small polygons...", flush=True)

clipped = clipped[
    clipped["area_hectares"] >= 0.1
].copy()

if clipped.empty:
    raise ValueError("No polygons remain after filtering!")

clipped["water_id"] = range(1, len(clipped) + 1)

# 8. Save results
print("Step 8: Saving results...", flush=True)

Path("outputs").mkdir(exist_ok=True)

clipped.to_file(
    "outputs/clipped_water_bodies.gpkg",
    driver="GPKG"
)

study_area.to_file(
    "outputs/study_area.gpkg",
    driver="GPKG"
)

print("\nClipping completed successfully!")
print("District:", DISTRICT_NAME)
print("Water polygons:", len(clipped))
print(
    "Total water area:",
    round(clipped["area_hectares"].sum(), 2),
    "hectares"
)
