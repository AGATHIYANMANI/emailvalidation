
import numpy as np
import rasterio
import matplotlib.pyplot as plt
import pandas as pd

from rasterio.warp import reproject, Resampling
from pyproj import CRS

print("Loading NDWI and MNDWI data...")

# Read district-level MNDWI
with rasterio.open("outputs/MNDWI.tif") as src:
    mndwi = src.read(1).astype("float32")
    transform = src.transform
    crs = src.crs
    mndwi_nodata = src.nodata

# Align NDWI to the same district grid
ndwi = np.full(mndwi.shape, -9999, dtype="float32")

with rasterio.open("outputs/NDWI.tif") as src:
    reproject(
        source=rasterio.band(src, 1),
        destination=ndwi,
        src_transform=src.transform,
        src_crs=src.crs,
        src_nodata=src.nodata,
        dst_transform=transform,
        dst_crs=crs,
        dst_nodata=-9999,
        resampling=Resampling.nearest
    )

# Compare only pixels valid in both methods
valid = (
    (ndwi != -9999) &
    (mndwi != mndwi_nodata) &
    np.isfinite(ndwi) &
    np.isfinite(mndwi)
)

if not valid.any():
    raise ValueError("No common valid pixels found!")

# Detect water
ndwi_water = valid & (ndwi > 0)
mndwi_water = valid & (mndwi > 0)

# Calculate pixel area in square metres
projected_crs = CRS.from_user_input(crs)

if not projected_crs.is_projected:
    raise ValueError("A projected CRS is required!")

unit_factor = projected_crs.axis_info[0].unit_conversion_factor

pixel_area = abs(
    transform.a * transform.e -
    transform.b * transform.d
) * unit_factor ** 2

# Calculate statistics
ndwi_count = np.count_nonzero(ndwi_water)
mndwi_count = np.count_nonzero(mndwi_water)

common_water = np.count_nonzero(
    ndwi_water & mndwi_water
)

agreement = (
    np.count_nonzero(
        valid & (ndwi_water == mndwi_water)
    ) / np.count_nonzero(valid)
) * 100

stats = pd.DataFrame({
    "Method": ["NDWI", "MNDWI"],
    "Water_Pixels": [ndwi_count, mndwi_count],
    "Water_Area_Hectares": [
        ndwi_count * pixel_area / 10000,
        mndwi_count * pixel_area / 10000
    ],
    "Water_Area_km2": [
        ndwi_count * pixel_area / 1000000,
        mndwi_count * pixel_area / 1000000
    ]
})

stats = stats.round(3)

stats.to_csv(
    "outputs/water_index_comparison.csv",
    index=False
)

print("\nWATER INDEX COMPARISON")
print(stats.to_string(index=False))

print("\nCommon valid pixels:", np.count_nonzero(valid))
print("Common water pixels:", common_water)
print("Classification agreement:", round(agreement, 2), "%")

# Create comparison maps
fig, axes = plt.subplots(1, 2, figsize=(14, 7))

axes[0].imshow(
    np.where(valid, ndwi_water, np.nan),
    cmap="Blues",
    vmin=0,
    vmax=1
)
axes[0].set_title("NDWI Water Detection")
axes[0].axis("off")

axes[1].imshow(
    np.where(valid, mndwi_water, np.nan),
    cmap="Blues",
    vmin=0,
    vmax=1
)
axes[1].set_title("MNDWI Water Detection")
axes[1].axis("off")

plt.suptitle("NDWI vs MNDWI Comparison")
plt.tight_layout()

plt.savefig(
    "outputs/water_index_comparison.png",
    dpi=300
)

plt.show()

# Create area comparison chart
plt.figure(figsize=(8, 6))

plt.bar(
    stats["Method"],
    stats["Water_Area_Hectares"],
    color=["royalblue", "teal"]
)

plt.title("Water Area Comparison")
plt.ylabel("Water Area (Hectares)")
plt.xlabel("Detection Method")
plt.tight_layout()

plt.savefig(
    "outputs/water_area_comparison_chart.png",
    dpi=300
)

print("\nComparison completed successfully!")

plt.show()
