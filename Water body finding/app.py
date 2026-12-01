
import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import plotly.express as px
from pathlib import Path

# Page configuration
st.set_page_config(
    page_title="Water Body Detection System",
    page_icon="🌊",
    layout="wide"
)

OUTPUT = Path("outputs")
MAPS = Path("maps")

# Custom styling
st.markdown("""
<style>
    .stApp {
        background-color: #f0f7fc;
        color: #16324f;
    }

    [data-testid="stSidebar"] {
        background-color: #dceefa;
    }

    [data-testid="stSidebar"] * {
        color: #16324f;
    }

    [data-testid="stMetric"] {
        background-color: white;
        padding: 18px;
        border-radius: 12px;
        border: 1px solid #d6e5ef;
        color: #16324f;
    }

    h1, h2, h3 {
        color: #075985;
    }
</style>
""", unsafe_allow_html=True)

# Load CSV files
@st.cache_data
def load_csv(path):
    return pd.read_csv(path)

# Sidebar
st.sidebar.title("🌊 Water Body Mapping")

st.sidebar.markdown(
    "GIS and Remote Sensing Application"
)

page = st.sidebar.radio(
    "Navigation",
    [
        "Home",
        "Interactive Map",
        "Water Body Analysis",
        "NDWI vs MNDWI",
        "Download Results"
    ]
)

st.sidebar.divider()
st.sidebar.info(
    "Satellite: Landsat 8/9\n\n"
    "Resolution: 30 metres\n\n"
    "Study Area: Chennai\n\n"
    "Methods: NDWI and MNDWI"
)

# HOME PAGE
if page == "Home":

    st.title("🌊 Water Body Detection and Mapping")

    st.subheader(
        "GIS-Based Surface Water Monitoring System"
    )

    st.write("""
    This application uses satellite imagery and
    Geographic Information Systems to detect,
    map and analyse surface water bodies.

    Water bodies are identified using NDWI and
    MNDWI spectral indices from Landsat imagery.
    """)

    stats_path = OUTPUT / "final_statistics.csv"

    if stats_path.exists():

        stats = load_csv(stats_path)

        values = dict(
            zip(stats["Metric"], stats["Value"])
        )

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Water Polygons",
            f"{values.get('Detected water polygons', 0):,.0f}"
        )

        col2.metric(
            "Water Area",
            f"{values.get('Detected water area (km2)', 0):,.2f} km²"
        )

        col3.metric(
            "District Area",
            f"{values.get('District area (km2)', 0):,.2f} km²"
        )

        col4.metric(
            "Detected Coverage",
            f"{values.get('Detected district water coverage (%)', 0):.2f}%"
        )

    st.divider()

    st.subheader("Project Methodology")

    st.graphviz_chart("""
    digraph {
        rankdir=TB;
        node [shape=box, style=rounded];

        A [label="Landsat Satellite Data"];
        B [label="Image Preprocessing"];
        C [label="NDWI and MNDWI"];
        D [label="Water Classification"];
        E [label="Polygon Extraction"];
        F [label="District Boundary Clipping"];
        G [label="Area Analysis"];
        H [label="GIS Web Dashboard"];

        A -> B -> C -> D -> E -> F -> G -> H;
    }
    """)

    st.subheader("Project Objectives")

    st.markdown("""
    - Detect surface water using satellite imagery.
    - Map water bodies using GIS.
    - Calculate detected water body areas.
    - Compare NDWI and MNDWI methods.
    - Present results through an interactive dashboard.
    """)

# INTERACTIVE MAP PAGE
elif page == "Interactive Map":

    st.title("🗺️ Interactive Water Body Map")

    st.write(
        "Explore detected water bodies and district boundaries."
    )

    map_path = MAPS / "final_water_map.html"

    if map_path.exists():

        html = map_path.read_text(encoding="utf-8")

        components.html(
            html,
            height=700,
            scrolling=False
        )

        st.caption(
            "Blue: Detected water bodies | "
            "Yellow: District boundary"
        )

    else:
        st.error("Run final_map.py first.")

# WATER BODY ANALYSIS PAGE
elif page == "Water Body Analysis":

    st.title("📊 Water Body Area Analysis")

    stats_path = OUTPUT / "final_statistics.csv"
    details_path = OUTPUT / "final_water_details.csv"

    if stats_path.exists():

        stats = load_csv(stats_path)

        st.subheader("Summary Statistics")
        st.dataframe(
            stats,
            use_container_width=True,
            hide_index=True
        )

    if details_path.exists():

        water = load_csv(details_path)

        st.subheader("Largest Detected Water Polygons")

        top_n = st.slider(
            "Number of polygons to display",
            min_value=5,
            max_value=50,
            value=10
        )

        largest = water.nlargest(
            top_n, "area_hectares"
        ).copy()

        largest["water_id"] = (
            largest["water_id"].astype(str)
        )

        fig = px.bar(
            largest,
            x="water_id",
            y="area_hectares",
            color="area_hectares",
            color_continuous_scale="Blues",
            labels={
                "water_id": "Water Body ID",
                "area_hectares": "Area (Hectares)"
            },
            title="Largest Detected Water Polygons"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

        st.subheader("Area Distribution")

        fig2 = px.histogram(
            water,
            x="area_hectares",
            nbins=40,
            title="Water Polygon Area Distribution"
        )

        st.plotly_chart(
            fig2,
            use_container_width=True
        )

        st.subheader("Detailed Water Body Data")

        st.dataframe(
            water,
            use_container_width=True,
            hide_index=True
        )

# NDWI VS MNDWI PAGE
elif page == "NDWI vs MNDWI":

    st.title("🔬 NDWI vs MNDWI Comparison")

    col1, col2 = st.columns(2)

    with col1:

        st.subheader("NDWI")

        st.latex(
            r"NDWI=\frac{Green-NIR}{Green+NIR}"
        )

        st.write("Landsat Bands: B3 and B5")

    with col2:

        st.subheader("MNDWI")

        st.latex(
            r"MNDWI=\frac{Green-SWIR}{Green+SWIR}"
        )

        st.write("Landsat Bands: B3 and B6")

    comparison_path = (
        OUTPUT / "water_index_comparison.png"
    )

    if comparison_path.exists():

        st.image(
            str(comparison_path),
            caption="Water Detection Comparison",
            use_container_width=True
        )

    csv_path = OUTPUT / "water_index_comparison.csv"

    if csv_path.exists():

        comparison = load_csv(csv_path)

        st.dataframe(
            comparison,
            use_container_width=True,
            hide_index=True
        )

        fig = px.bar(
            comparison,
            x="Method",
            y="Water_Area_Hectares",
            color="Method",
            text_auto=".2f",
            title="Detected Water Area Comparison"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )

    st.info(
        "Higher detected water area does not "
        "necessarily mean higher accuracy."
    )

# DOWNLOAD PAGE
elif page == "Download Results":

    st.title("📥 Download Project Results")

    files = [
        (
            OUTPUT / "final_statistics.csv",
            "Download Summary Statistics",
            "text/csv"
        ),
        (
            OUTPUT / "final_water_details.csv",
            "Download Water Body Details",
            "text/csv"
        ),
        (
            OUTPUT / "water_index_comparison.csv",
            "Download NDWI vs MNDWI Results",
            "text/csv"
        ),
        (
            OUTPUT / "clipped_water_bodies.gpkg",
            "Download Water Body GIS Data",
            "application/geopackage+sqlite3"
        ),
        (
            OUTPUT / "MNDWI.tif",
            "Download MNDWI Raster",
            "image/tiff"
        ),
        (
            MAPS / "final_water_map.html",
            "Download Interactive Map",
            "text/html"
        )
    ]

    for path, label, mime in files:

        if path.exists():

            st.download_button(
                label=label,
                data=path.read_bytes(),
                file_name=path.name,
                mime=mime
            )

        else:
            st.warning(f"Missing file: {path.name}")

# Footer
st.divider()

st.caption(
    "Water Body Detection and Mapping System | "
    "Python | GIS | Remote Sensing | Landsat"
)

st.caption(
    "Preliminary satellite-based detections. "
    "Independent accuracy validation is required."
)
