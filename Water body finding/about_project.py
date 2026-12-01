
import streamlit as st

st.title("About the Project")

st.header("GIS-Based Water Body Detection and Mapping")

st.write("""
This project uses Geographic Information Systems
and satellite remote sensing techniques to detect,
map and analyse surface water bodies.
""")

st.header("Project Objectives")

st.markdown("""
- Automatically detect surface water bodies.
- Identify water using Landsat satellite imagery.
- Compare NDWI and MNDWI detection methods.
- Calculate water body areas.
- Provide district-level geographic analysis.
- Display results through interactive maps.
- Export results for further GIS analysis.
""")

st.header("Technologies Used")

st.table({
    "Technology": [
        "Python",
        "Streamlit",
        "Rasterio",
        "GeoPandas",
        "NumPy",
        "Folium",
        "Pandas",
        "Plotly",
        "Landsat 8/9"
    ],
    "Purpose": [
        "Programming",
        "Web application",
        "Raster image processing",
        "Geographic data analysis",
        "Numerical calculations",
        "Interactive mapping",
        "Statistical analysis",
        "Data visualization",
        "Satellite imagery"
    ]
})

st.header("Detection Algorithms")

col1, col2 = st.columns(2)

with col1:
    st.subheader("NDWI")

    st.latex(
        r"NDWI=\frac{Green-NIR}{Green+NIR}"
    )

    st.write("Landsat Band 3 and Band 5")

with col2:
    st.subheader("MNDWI")

    st.latex(
        r"MNDWI=\frac{Green-SWIR}{Green+SWIR}"
    )

    st.write("Landsat Band 3 and Band 6")

st.header("System Workflow")

st.graphviz_chart("""
digraph {
    rankdir=TB;
    node [shape=box, style=rounded];

    A [label="Satellite Data Collection"];
    B [label="District Selection"];
    C [label="Image Preprocessing"];
    D [label="NDWI / MNDWI Calculation"];
    E [label="Water Classification"];
    F [label="Polygon Extraction"];
    G [label="Area Calculation"];
    H [label="Interactive GIS Mapping"];
    I [label="Result Export"];

    A -> B -> C -> D -> E -> F -> G -> H -> I;
}
""")

st.header("Applications")

st.markdown("""
- Water resource management
- Environmental monitoring
- Lake and reservoir mapping
- Agricultural water resource planning
- Urban water body monitoring
- Flood and drought assessment with suitable imagery
""")

st.header("Project Limitations")

st.write("""
The current system processes one Landsat scene
at a time. Detection results depend on image
quality, cloud coverage, spatial resolution
and the selected classification threshold.

Independent reference data is required to
establish detection accuracy.
""")

st.success(
    "Developed using Python, GIS and Remote Sensing."
)
