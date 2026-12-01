
import streamlit as st
import numpy as np
import rasterio
import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd
import folium

from rasterio.io import MemoryFile
from rasterio.mask import mask
from rasterio.features import shapes, geometry_mask
from shapely.geometry import shape
from streamlit_folium import st_folium
from pyproj import CRS
from pathlib import Path

# Page configuration
st.set_page_config(
    page_title="Automatic Water Detection",
    page_icon="🌊",
    layout="wide"
)

st.title("🌊 Automatic Water Body Detection")

st.write(
    "Upload Landsat satellite bands to detect "
    "and map water bodies automatically."
)

# Load district boundaries
@st.cache_data
def load_districts():
    return gpd.read_file(
        "outputs/tamil_nadu_districts.gpkg"
    )

districts = load_districts()

# Sidebar configuration
st.sidebar.header("Detection Settings")

selected_district = st.sidebar.selectbox(
    "Select District",
    sorted(districts["DISTRICT"].unique())
)

method = st.sidebar.radio(
    "Detection Method",
    ["NDWI", "MNDWI"]
)

threshold = st.sidebar.slider(
    "Water Detection Threshold",
    min_value=-0.5,
    max_value=0.5,
    value=0.0,
    step=0.05
)

# Select district
district = districts[
    districts["DISTRICT"] == selected_district
].copy()

district["geometry"] = district.geometry.make_valid()

# Satellite band uploads
st.header("1. Upload Satellite Images")

green_file = st.file_uploader(
    "Upload Green Band (SR_B3)",
    type=["tif", "tiff"]
)

if method == "NDWI":
    second_band = "B5"
    second_label = "Upload NIR Band (SR_B5)"
else:
    second_band = "B6"
    second_label = "Upload SWIR Band (SR_B6)"

second_file = st.file_uploader(
    second_label,
    type=["tif", "tiff"]
)

qa_file = st.file_uploader(
    "Upload QA_PIXEL Band",
    type=["tif", "tiff"]
)

st.caption(
    "All files must belong to the same Landsat "
    "8/9 Collection 2 Level-2 scene."
)

# Processing function
def process_images(green_file, second_file, qa_file):

    # Read Green Band
    with MemoryFile(green_file.getvalue()) as mem:
        with mem.open() as src:

            boundary = district.to_crs(src.crs)

            geometries = list(boundary.geometry)

            grid = (
                src.shape,
                src.transform,
                src.crs
            )

            green_raw, transform = mask(
                src,
                geometries,
                crop=True,
                filled=False
            )

            profile = src.profile.copy()

    # Read NIR or SWIR Band
    with MemoryFile(second_file.getvalue()) as mem:
        with mem.open() as src:

            if (
                src.shape,
                src.transform,
                src.crs
            ) != grid:
                raise ValueError(
                    "Satellite band grids do not match."
                )

            second_raw, _ = mask(
                src,
                geometries,
                crop=True,
                filled=False
            )

    # Read quality assessment band
    with MemoryFile(qa_file.getvalue()) as mem:
        with mem.open() as src:

            if (
                src.shape,
                src.transform,
                src.crs
            ) != grid:
                raise ValueError(
                    "QA band grid does not match."
                )

            qa_raw, _ = mask(
                src,
                geometries,
                crop=True,
                filled=False
            )

    # Identify valid pixels
    valid = (
        ~np.ma.getmaskarray(green_raw[0]) &
        ~np.ma.getmaskarray(second_raw[0]) &
        ~np.ma.getmaskarray(qa_raw[0])
    )

    # Landsat reflectance scaling
    green = (
        green_raw[0].data.astype("float32")
        * 0.0000275 - 0.2
    )

    second = (
        second_raw[0].data.astype("float32")
        * 0.0000275 - 0.2
    )

    qa = qa_raw[0].data

    # Remove clouds, shadows, snow and fill
    valid &= (qa & 63) == 0

    valid &= (
        np.isfinite(green) &
        np.isfinite(second) &
        (green >= 0) &
        (second >= 0)
    )

    denominator = green + second

    valid &= denominator > 1e-6

    if not valid.any():
        raise ValueError(
            "No valid satellite pixels in this district."
        )

    # Calculate water index
    index = np.full(
        green.shape,
        np.nan,
        dtype="float32"
    )

    index[valid] = (
        (green[valid] - second[valid]) /
        denominator[valid]
    )

    # Classify water pixels
    water = valid & (index > threshold)

    return index, water, valid, transform, profile


# Detection button
if st.button(
    "Start Water Body Detection",
    type="primary"
):

    st.session_state.pop("detection_result", None)

    if not all([green_file, second_file, qa_file]):

        st.warning(
            "Please upload all three satellite bands."
        )

    else:

        try:
            # Verify standard Landsat filenames
            files = [
                (green_file, "_SR_B3.TIF"),
                (second_file, f"_SR_{second_band}.TIF"),
                (qa_file, "_QA_PIXEL.TIF")
            ]

            scene_ids = []

            for file, suffix in files:

                name = file.name.upper()

                if not name.endswith(suffix):
                    raise ValueError(
                        f"Incorrect band: {file.name}. "
                        f"Expected {suffix}"
                    )

                scene_ids.append(
                    name[:-len(suffix)]
                )

            if len(set(scene_ids)) != 1:
                raise ValueError(
                    "Uploaded bands belong to "
                    "different satellite scenes."
                )

            with st.spinner(
                "Processing satellite images..."
            ):

                result = process_images(
                    green_file,
                    second_file,
                    qa_file
                )

                st.session_state["detection_result"] = {
                    "data": result,
                    "district": selected_district,
                    "method": method,
                    "threshold": threshold,
                    "scene": scene_ids[0]
                }

        except Exception as error:

            st.error(str(error))


# Display processed results
if "detection_result" in st.session_state:

    saved = st.session_state["detection_result"]

    if (
        saved["district"] != selected_district or
        saved["method"] != method or
        saved["threshold"] != threshold
    ):
        st.warning(
            "Settings changed. Run detection again."
        )
        st.stop()

    index, water, valid, transform, profile = saved["data"]

    st.success(
        "Water body detection completed successfully!"
    )

    st.caption(
        f"Processed scene: {saved['scene']} — "
        "Run detection again after changing uploaded files."
    )

    # Calculate pixel area
    crs = CRS.from_user_input(profile["crs"])

    if not crs.is_projected:
        st.error("Projected coordinate system required.")
        st.stop()

    unit_factor = crs.axis_info[0].unit_conversion_factor

    pixel_area = abs(
        transform.a * transform.e -
        transform.b * transform.d
    ) * unit_factor ** 2

    water_pixels = int(np.count_nonzero(water))
    valid_pixels = int(np.count_nonzero(valid))

    water_area = water_pixels * pixel_area

    water_hectares = water_area / 10000

    water_km2 = water_area / 1000000

    percentage = (
        water_pixels / valid_pixels
    ) * 100

    # Estimate valid district coverage
    projected_district = district.to_crs(
        profile["crs"]
    )

    district_area = (
        projected_district.geometry.union_all().area
        * unit_factor ** 2
    )

    valid_coverage = (
        valid_pixels * pixel_area / district_area
    ) * 100

    # Display statistics
    st.header("2. Detection Results")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Water Pixels",
        f"{water_pixels:,}"
    )

    col2.metric(
        "Water Area",
        f"{water_hectares:,.2f} ha"
    )

    col3.metric(
        "Water Area",
        f"{water_km2:,.3f} km²"
    )

    col4.metric(
        "Water in Valid Pixels",
        f"{percentage:.2f}%"
    )

    st.info(
        f"Approximate valid district coverage: "
        f"{valid_coverage:.2f}%"
    )

    if valid_coverage < 95:
        st.warning(
            "Some district areas are outside the scene "
            "or contain invalid pixels. Results are partial."
        )

    # Display index and water mask
    st.header("3. Water Detection Visualization")

    fig, axes = plt.subplots(
        1, 2, figsize=(12, 6)
    )

    im = axes[0].imshow(
        index,
        cmap="RdYlBu",
        vmin=-1,
        vmax=1
    )

    axes[0].set_title(
        f"{saved['method']} Index"
    )

    axes[0].axis("off")

    fig.colorbar(
        im,
        ax=axes[0],
        fraction=0.046
    )

    axes[1].imshow(
        np.where(valid, water, np.nan),
        cmap="Blues",
        vmin=0,
        vmax=1
    )

    axes[1].set_title("Detected Water Mask")
    axes[1].axis("off")

    plt.tight_layout()

    st.pyplot(fig)

    plt.close(fig)

    # Convert water pixels to polygons
    st.header("4. Interactive Water Body Map")

    polygons = [
        shape(geom)
        for geom, value in shapes(
            water.astype("uint8"),
            mask=water,
            transform=transform,
            connectivity=4
        )
        if value == 1
    ]

    # Create satellite map
    boundary = district.to_crs(epsg=4326)

    minx, miny, maxx, maxy = boundary.total_bounds

    m = folium.Map(
        location=[
            (miny + maxy) / 2,
            (minx + maxx) / 2
        ],
        zoom_start=10,
        tiles=None,
        prefer_canvas=True
    )

    folium.TileLayer(
        tiles=(
            "https://server.arcgisonline.com/"
            "ArcGIS/rest/services/World_Imagery/"
            "MapServer/tile/{z}/{y}/{x}"
        ),
        attr="Esri World Imagery",
        name="Satellite Imagery"
    ).add_to(m)

    folium.GeoJson(
        boundary,
        name="District Boundary",
        style_function=lambda feature: {
            "color": "yellow",
            "weight": 3,
            "fillOpacity": 0
        }
    ).add_to(m)

    if polygons:

        gdf = gpd.GeoDataFrame(
            geometry=polygons,
            crs=profile["crs"]
        )

        gdf["area_hectares"] = (
            gdf.geometry.area
            * unit_factor ** 2 / 10000
        )

        gdf["water_id"] = range(
            1, len(gdf) + 1
        )

        st.write(
            "Detected water polygons:", len(gdf)
        )

        display = gdf.copy()

        display["geometry"] = (
            display.geometry.simplify(
                10 / unit_factor,
                preserve_topology=True
            )
        )

        display["area_hectares"] = (
            display["area_hectares"].round(2)
        )

        display = display.to_crs(epsg=4326)

        folium.GeoJson(
            display,
            name="Detected Water Bodies",
            style_function=lambda feature: {
                "color": "#0066ff",
                "fillColor": "#00bfff",
                "weight": 1,
                "fillOpacity": 0.5
            },
            tooltip=folium.GeoJsonTooltip(
                fields=[
                    "water_id",
                    "area_hectares"
                ],
                aliases=[
                    "Water ID:",
                    "Area (ha):"
                ]
            )
        ).add_to(m)

    folium.LayerControl().add_to(m)

    m.fit_bounds([
        [miny, minx],
        [maxy, maxx]
    ])

    st_folium(
        m,
        width=1200,
        height=600,
        returned_objects=[]
    )

    # Download results
    st.header("5. Download Results")

    stats = pd.DataFrame({
        "District": [saved["district"]],
        "Scene": [saved["scene"]],
        "Method": [saved["method"]],
        "Threshold": [saved["threshold"]],
        "Water_Pixels": [water_pixels],
        "Water_Area_Hectares": [water_hectares],
        "Water_Area_km2": [water_km2],
        "Water_Valid_Percentage": [percentage],
        "Valid_District_Coverage": [valid_coverage]
    })

    st.dataframe(stats, hide_index=True)

    st.download_button(
        "Download Water Statistics CSV",
        data=stats.to_csv(index=False),
        file_name="automatic_water_statistics.csv",
        mime="text/csv"
    )

    # Generate downloadable GeoTIFF
    water_mask = np.full(
        water.shape, 255, dtype="uint8"
    )

    water_mask[valid] = 0
    water_mask[water] = 1

    profile.update(
        driver="GTiff",
        height=water.shape[0],
        width=water.shape[1],
        transform=transform,
        count=1,
        dtype="uint8",
        nodata=255,
        compress="lzw"
    )

    with MemoryFile() as mem:

        with mem.open(**profile) as dst:
            dst.write(water_mask, 1)

        raster_bytes = mem.read()

    st.download_button(
        "Download Water Mask GeoTIFF",
        data=raster_bytes,
        file_name=f"{saved['method']}_water_mask.tif",
        mime="image/tiff"
    )

st.divider()

st.caption(
    "GIS Water Body Detection System | "
    "Python | Landsat | NDWI | MNDWI"
)
