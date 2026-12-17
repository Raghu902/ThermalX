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






