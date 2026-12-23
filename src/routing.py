import geopandas as gpd
import osmnx as ox
import os
import networkx as nx


print("Loading Parramatta intersections and heat weighted pathways..")
nodes = gpd.read_file("data/parramatta.nodes.gpkg").set_index("osmid") #unique id for each node
hedges = gpd.read_file("data/parramatta.weighted.gpkg").set_index(["u", "v", "key"]) #u - start intersec id, v - end intersec id, key incase two paths lead to the same point

#Simulation Testing - Remove later pls
hw = hedges["highway"].astype(str)
park_path = hw.str.contains("footway|path|cycleway|pedestrian|steps", case=False, na=False)
quietst = hw.str.contains("residential|living_street|service", case=False, na=False)
hot_road = hw.str.contains("primary|secondary|trunk|tertiary", case=False, na=False)

hedges.loc[park_path, "shade_pct"] = hedges.loc[park_path, "shade_pct"].clip(lower=0.72)
hedges.loc[quietst,   "shade_pct"] = hedges.loc[quietst,   "shade_pct"].clip(lower=0.35)
#simulated true thermal stress factor

sun_exp = 1.0 - hedges["shade_pct"]
asphalt_pen = 1.0
hedges["thermal_fact"] = (0.35 + (1.65 * (sun_exp ** 1.5)) + (hot_road.astype(float) * 0.45))
hedges["heat_cost"] = hedges["length"] * hedges["thermal_fact"]



G = ox.graph_from_gdfs(nodes, hedges)

startgps = gpd.GeoSeries([gpd.points_from_xy([151.0011], [-33.8151])[0]], crs="EPSG:4326").to_crs("EPSG:7856").iloc[0]
endgps = gpd.GeoSeries([gpd.points_from_xy([150.9876], [-33.8058])[0]], crs="EPSG:4326").to_crs("EPSG:7856").iloc[0]

originaln = ox.nearest_nodes(G, X=startgps.x, Y=startgps.y)
finaln = ox.nearest_nodes(G, X=endgps.x, Y=endgps.y)

shortroute = nx.shortest_path(G, originaln, finaln, weight="length")
coolroute = nx.shortest_path(G, originaln, finaln, weight="heat_cost")

print(f"Identified route options... \nShort route uses {len(shortroute)} intersections while the cooler route uses {len(coolroute)} intersections")



def sumroute(route_nodes, label):
    route_gdf = ox.routing.route_to_gdf(G, route_nodes) #making a mini grid to display calcs
    total_dist = route_gdf["length"].sum() #total length of foot paths and adds
    total_heat = route_gdf["heat_cost"].sum() #sums heta scores up for the trip
    avgshade = (route_gdf["shade_pct"] * route_gdf["length"]).sum() / total_dist * 100 # #total shaded m / total length m
    print(f"\n  {label}  ")
    print(f"Distance --> {total_dist:.0f} m")
    print(f"Average Shade --> {avgshade:.1f}%")
    print(f"Total Heat --> {total_heat:.0f} units \n")
    return route_gdf, total_dist, total_heat, avgshade

short_gdf, short_dist, short_heat, _ = sumroute(shortroute, "Shortest Route")
cool_gdf, cool_dist, cool_heat, _ = sumroute(coolroute, "ThermalX's algorithm based route for the coolest possible route.")



heat_saved_pct = ((short_heat - cool_heat) / short_heat) * 100
extra_walk_m = cool_dist - short_dist
print(f"The result shows that ThermalX's route cuts heat exposure by {heat_saved_pct:.1f}% with only a {extra_walk_m:+.0f}m difference!")

#making collected data read to be displayed on a future website 
os.makedirs("web/data", exist_ok=True)
short_gdf.to_crs("EPSG:4326").to_file("web/data/shortest_route.geojson", driver = "GeoJSON")
cool_gdf.to_crs("EPSG:4326").to_file("web/data/coolest_route.geojson", driver="GeoJSON")

cooling = gpd.read_file("data/parramatta.cooling.gpkg").to_crs("EPSG:4326")
cooling.to_file("web/data/cooling_nodes.geojson", driver="GeoJSON")

print("Exported web/data/shortest_route.geojson, coolest_route.geojson and cooling_nodes.geojson .")

