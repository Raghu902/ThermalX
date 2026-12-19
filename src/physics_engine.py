import math
import pandas as pd
import geopandas as gpd
import pvlib #solar phys lib

LAT, LON = -33.8151, 151.0011
TZ = "Australia/Sydney"

print("Loading saved map layers created by map_build.py")

edges = gpd.read_file("data/parramatta.edges.gpkg")
buildings = gpd.read_file("data/parramatta.buildings.gpkg")
cooling = gpd.read_file("data/parramatta.cooling.gpkg")

simulation_time = pd.DatetimeIndex(["2026-01-15 14:00:00"], tz=TZ)

solar_position = pvlib.solarposition.get_solarposition(simulation_time, LAT, LON)
sun_elevation = float(solar_position["apparent_elevation"].iloc[0]) #apparent elev refers to the height of the sun above horizon in 0-90 deg and tiny corrections relative to the earth's atmosphere bends
sun_azimuth = float(solar_position["azimuth"].iloc[0]) #azimuth is the compass direction 0-360 degrees, iloc[0] tells python to treat it as a float decimal instead of a table


shadow_azimuth = (sun_azimuth + 180) % 360 #360 to counteract against values past 360

if sun_elevation > 0:
    shadow_factor = 1.0 / math.tan(math.radians(sun_elevation)) # tan(elev) = height/shadow_length --> shadow_length = height x 1/tan(elev)
else:
    shadow_factor = 0.0

print(f"At 2PM in Parramatta, the sun elevation is {sun_elevation:.1f}° and the shadow direction is {shadow_azimuth:.1f}°.") #:.1f or :.2f mean to round to 1 or 2 dp during printing. f stands for fixed float point like 0.45 instead of sci notif
print(f"The shadow length multipler is {shadow_factor:.2f} x building height.")



#Footpath shadow calcs
from shapely.affinity import translate #from GeoPandas

print("Creating and casting 3D shadows for collected building data in Parramatta.")
rad = math.radians(shadow_azimuth)
dx_unit = math.sin(rad)
dy_unit = math.cos(rad)
#dx and dy refer to delta x and delta y which helps find how many metres moved east/west (dx) and north/south(dy)

def cbuilding_shadow(row):
    dist = row["heightm"] * shadow_factor
    if dist <= 0:
        return row.geomtery #buildiings polygon shape
    shifted = translate(row.geometry, xoff=dx_unit * dist, yoff = dy_unit * dist) #X offset in m and Y offset in m
    return row.geometry.union(shifted).convex_hull # groups original building data and the roof footprint (shifted) tog while convex_hull helps make the roof shadow one solid polylgon by joining building base and shadow tip

shadows = buildings.apply(cbuilding_shadow, axis=1)

total_shadow = shadows.union_all() # helps merge all seperate shadow shapes into one single shadow layer to reduce counting overlapping shadows

#shade_pct is the column name created in the edges table --> Shade Percentage stored as a decimal between 0.0 and 1.0
edges["shade_pct"] = edges.geometry.intersection(total_shadow).length / edges.geometry.length #measures how much of the footpath is inside shade and divdides shaded length with total length to get fraction (0-1.0) of how shaded it is.
edges["shade_pct"] = edges["shade_pct"].fillna(0.0).clip(0.0, 1.0) #forces answer to stay  between 0.0 and 1.0 incase of rounding error.

print(f"The average footpath shade at 2PM is {edges['shade_pct'].mean() * 100:.1f}%.")


#Surface Thermal Inertia + Cooling Factors (Wind etc)
#OSM stores footpaths with different tags such as footway path residential etc, park paths as path or track and asphalt roads as primary, secondary etc which can add on to the cooling factors as asphalt roads tend to store heat.
#syd summer usually blows breezes from northeast 
print("Calculating surface thermal inertia and cooling factors...")
def surfaceheat_factor(highway_val):
    text = str(highway_val).lower()
    if any(k in text for k in ["path", "track", "cycleway", "pedestrian"]):
        return (0.85) #15% cooler as no asphalt roads etc and within gardens or shaded corriors
    if any(k in text for k in ["primary", "secondary", "trunk", "tertiary"]):
        return 1.35 #35% hotter as asphalt heat 
    return 1.05 #5% warmer from standardised concrete footpaths

edges["surface_factor"] = edges["highway"].apply(surfaceheat_factor)


wind_dir = 65.0 #typical syd afternoon sea breeze 65 deg
angle_diff = (edges["bearing"].fillna(0) - wind_dir).abs() % 180 #abs turns negative differences to + and %180 is to treat a breeze at 65 deg or 245 deg (back breeze) identically
alignment = 1.0 - (angle_diff.apply(lambda d: min(d, 180 - d)) / 90.0) # finds sharpest angle between the street and the wind between 0-90 deg --> 0 deg blows down the steet while 90 deg hits buildings sideways #lambda us a tiny anonymous function that replaces the need for writing a full def code line and instead allows for a mini formula in this case takes each rows number (d) and returns the smaller of d or 180-d.
edges["wind_cooling"] = 1.0 - (0.15 * alignment) #applies 15% cooling on streets lined with sea breeze while cross streets dont account for wind cooling

#30m buffer zone near cooling factors
cooling_zone = cooling.geometry.buffer(30).union_all()
near_cooling = edges.geometry.intersects(cooling_zone)
edges["cooling_factor"] = near_cooling.map({True: 0.75, False: 1.0}) #25% heat drop near cooling zones

#dijkstra's heat cost calcs
sunexp_fac = 1.4 - (0.7 * edges["shade_pct"]) #full sun = 1.4, full shade = 0.7 while factoring in thermal inertia, wind cooling and cooling factors.
edges["heat_cost"] = (
    edges["length"]
    * sunexp_fac
    * edges["surface_factor"]
    * edges["wind_cooling"]
    * edges["cooling_factor"]
)

edges.to_file("data/parramatta.weighted.gpkg", driver="GPKG")
print("Saved heat_cost in data/parramatta.weighted.gpkg for all footpaths within data.")