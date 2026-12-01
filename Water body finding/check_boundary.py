
import geopandas as gpd

# Load district boundary shapefile
districts = gpd.read_file(
    "data/boundaries/District_Boundary_2D.shp"
)

print("Boundary file loaded successfully!")
print("Total records:", len(districts))

# Select Tamil Nadu
tamil_nadu = districts[
    districts["STATE_UT"] == "TAMIL NADU"
]

print("\nTamil Nadu districts:")

for district in sorted(tamil_nadu["DISTRICT"].unique()):
    print(district)

print("\nTotal Tamil Nadu districts:", len(tamil_nadu))
