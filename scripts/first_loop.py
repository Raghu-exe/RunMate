import os
import requests
import folium
import argparse
from folium import plugins


GEO_URL = "https://api.heigit.org/openrouteservice/v2/directions/foot-walking/geojson"
ORS_API_KEY = os.environ["ORS_API_KEY"]
CARTO_API_KEY = os.environ["CARTO_API_KEY"]
CARTO_TILES = "https://basemaps.cartocdn.com/rastertiles/light_all/{z}/{x}/{y}.png?key=" + os.environ["CARTO_API_KEY"]

parser = argparse.ArgumentParser(description="Pass coordinates and distance")

def coordinate(text):
    return float(text.strip(","))

parser.add_argument("coords", nargs=2, type=coordinate, help="Latitude Longitude")
parser.add_argument("-km", type=float, default=1, help="Distance in kilometers")
args = parser.parse_args()

def get_route(length, lat, long, seed):
    body = {
        "coordinates": [[long, lat]],
        "options": {"round_trip": {"length": length, "points": 4, "seed": seed}},
        "elevation": True,
    }
    response = requests.post(GEO_URL, json=body, headers={"Authorization": ORS_API_KEY}, timeout=30)
    response.raise_for_status()
    feature = response.json()["features"][0]
    p = feature["properties"]
    return p["summary"]["distance"], p.get("ascent"), feature["geometry"]["coordinates"]


target_distance = args.km * 1000
best_error = float("inf")
best = None

for seed in range(1, 6):
    requested = target_distance

    for attempt in range(2):
        actual, ascent, coordinates = get_route(requested, args.coords[0], args.coords[1], seed)
       
        error = abs(actual - target_distance) / target_distance
        print(f"seed {seed}, try {attempt + 1}: asked {requested:.0f}, got {actual:.0f}, error {error:.1%}")

        if error < best_error:
            best_error = error
            best = (seed, requested, actual, ascent, coordinates)
           
        if best_error < 0.05:
            break

        requested = requested * target_distance / actual
    
    if best_error < 0.05:
        break

seed, requested, actual, ascent, coordinates = best

lat_long_pairs = [[point[1], point[0]] for point in coordinates]

route_map = folium.Map(
    location=lat_long_pairs[0],
    tiles=CARTO_TILES,
    attr="© OpenStreetMap contributors © CARTO",
    zoom_start=15,
)

line = folium.PolyLine(
    locations=lat_long_pairs,
    color="blue",
    weight=5,
    opacity=0.8,
    tooltip="Sample Route",
).add_to(route_map)

plugins.PolyLineTextPath(
    line,
    text="  ►  ",  
    repeat=True,  
    offset=6, 
    attributes={"fill": "red", "font-weight": "bold", "font-size": "18"},
).add_to(route_map)

folium.Marker(lat_long_pairs[0], tooltip="Start/finish").add_to(route_map)
route_map.fit_bounds(lat_long_pairs)
route_map.save("data/route.html")

print(f"Best: seed {seed}, asked {requested:.0f}, got {actual:.0f} m, climb {ascent} m, error {best_error:.1%}")