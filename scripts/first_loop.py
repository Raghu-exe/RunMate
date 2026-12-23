import os
import requests

GEO_URL = "https://api.heigit.org/openrouteservice/v2/directions/foot-walking/geojson"
API_KEY = os.environ["ORS_API_KEY"]

def get_route(length, seed):
    body = {
        "coordinates": [[-74.4121, 40.5187]],
        "options": {"round_trip": {"length": length, "points": 4, "seed": seed}},
        "elevation": True,
    }
    response = requests.post(GEO_URL, json=body, headers={"Authorization": API_KEY}, timeout=30)
    response.raise_for_status()
    p = response.json()["features"][0]["properties"]
    return p["summary"]["distance"], p.get("ascent")


target_distance = 5000
best_error = float("inf")
best = None

for seed in range(1, 6):
    requested = target_distance

    for attempt in range(4):
        actual, ascent = get_route(requested, seed)
        error = abs(actual - target_distance) / target_distance
        print(f"seed {seed}, try {attempt + 1}: asked {requested:.0f}, got {actual:.0f}, error {error:.1%}")

        if error < best_error:
            best_error = error
            best = (seed, requested, actual, ascent)

        if error < 0.05:
            break

        requested = requested * target_distance / actual

seed, requested, actual, ascent = best
print(f"Best: seed {seed}, asked {requested:.0f}, got {actual:.0f} m, climb {ascent} m, error {best_error:.1%}")