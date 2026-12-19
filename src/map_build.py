import os
import osmnx as ox
import geopandas as gpd 
import pandas as pd 

CENTER = (-33.8151, 151.0011) #Coordinates of parra station
RADIUSM = 2500 #2.5km Radius
TARGET_CRS = "EPSG:7856" #sydney code from OSM

os.makedirs("data", exist_ok=True)
print("Visualising Parramatta street network.")

#Graphing Engine (Angles, Footpaths, Streets, Distance Conversions etc)
G = ox.graph_from_point(CENTER, dist=RADIUSM, network_type="walk")
G = ox.add_edge_bearings(G) # compass bearings to calculate wind tunneling effect later on
G_projection = ox.project_graph(G, to_crs=TARGET_CRS) #conversion to m

nodes, edges = ox.graph_to_gdfs(G_projection) # Dijkrista alg calcs later using vertex and edges (two tables)

#Geopackage map files
edges.to_file("data/parramatta.edges.gpkg", driver="GPKG")
nodes.to_file("data/parramatta.nodes.gpkg", driver="GPKG")

print(f"Saved datasets of {len(edges)} (Footpaths) and {len(nodes)} (Intersections).")


print("Downloading Parramatta buildings and calculating estimated heights..")

#building prints
buildings = ox.features_from_point(CENTER, tags={"building": True}, dist=RADIUSM)
buildings = buildings[buildings.geometry.type.isin(["Polygon", "MultiPolygon"])] #avoids single gps points which aren't buildings hence no shadows
buildings = buildings.to_crs(TARGET_CRS)


#building height measurements
heightm = pd.to_numeric(buildings.get("height"), errors="coerce") #coerce changes non numeric text values to NaN instead of crashing
levels = pd.to_numeric(buildings.get("building:levels"), errors="coerce")
buildings["heightm"] = heightm.fillna(levels * 3.5).fillna(7.0) #3.5 was used as it is the average metres per storey , 7.0 used as avg height if both heights and levels are missing

buildings = buildings[["heightm", "geometry"]]
buildings.to_file("data/parramatta.buildings.gpkg", driver="GPKG")



print(f"Saved {len(buildings)} building footprints along with their corespective heights.")


#COOLING
print(f"Downloading cooling systems such as water fountains, parks, airconditioned pathways within the inputted radius...")
#Dhiren, if you read this later on, the cooling systems we are looking for are hydration points such as bubblers, parks as they offer evapotranspiration cooling and malls as they can contain airconditioned pathways.

cooling_points = {
    "amenity": ["drinking_water", "fountain"],
    "leisure": ["park", "garden"],
    "shop": ["mall"]
}

cooling = ox.features_from_point(CENTER, tags=cooling_points, dist=RADIUSM)
cooling = cooling.to_crs(TARGET_CRS)

cooling["geometry"] = cooling.geometry.centroid #centroid refers to the geometric center of a shape, in our case, park polygons etc


def label_cooling(row):
    if row.get("amenity") in ["drinking_water", "fountain"]:
        return "water"
    if row.get("shop") == 'mall':
        return "ac_refuge"
    return "park"

cooling["cooling_type"] = cooling.apply(label_cooling, axis=1) #axis 1 refers to columns

cooling = cooling[["cooling_type", "geometry"]] #filtering
cooling.to_file("data/parramatta.cooling.gpkg", driver="GPKG")

print(f'Saved {len(cooling)} cooling functions across given radius.')






