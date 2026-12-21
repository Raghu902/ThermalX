import geopandas as gpd
import osmnx as ox
import networkx as nx


print("Loading Parramatta intersections and heat weighted pathways..")
nodes = gpd.read_file("data/parramatta.nodes.gpkg").set_index("osmid")
hedges = gpd.read_file("data/parramatta.weighted.gpkg").set_index(["u", "v", "key"])

G = ox.graph_from_gdfs(nodes, hedges)

startgps = gpd.GeoSeries([gpd.points_from_xy([151.0011], [-33.8151])[0]], crs="EPSG:4326").to_crs("EPSG:7856").iloc[0]
endgps = gpd.GeoSeries([gpd.points_from_xy([150.9876], [-33.8058])[0]], crs="EPSG:4326").to_crs("EPSG:7856").iloc[0]

originaln = ox.nearest_nodes(G, X=startgps.x, Y=startgps.y)
finaln = ox.nearest_nodes(G, X=endgps.x, Y=endgps.y)

shortroute = nx.shortest_path(G, originaln, finaln, weight="length")
coolroute = nx.shortest_path(G, originaln, finaln, weight="heat_cost")

print(f"Identified route options... \nShort route uses {len(shortroute)} intersections while the cooler route uses {len(coolroute)} intersections")
