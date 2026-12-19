#!/usr/bin/env python3
"""Make the route map's data: a simplified Philippines coastline as SVG path
data plus the trip's places, in one coordinate box the player draws and
animates (the plane flies the legs one after another).

    .venv/bin/python -I Web/tools/make_map.py PHL_GEOMETRY.json
PHL_GEOMETRY.json is the Philippines MultiPolygon from Natural Earth's
ne_10m_admin_0_countries (public domain). Writes Web/tools/route_map.json.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent / "route_map.json"
# Map box: west, east, south, north (degrees). Landscape, with room on the left
# (the South China Sea) for the legend.
WEST, EAST, SOUTH, NORTH = 113.6, 126.8, 8.6, 17.0
COS = math.cos(math.radians(12.5))
WIDTH = 1600
SCALE = WIDTH / ((EAST - WEST) * COS)
HEIGHT = round((NORTH - SOUTH) * SCALE)

PLACES = {
    "manila": ("Manila", 120.98, 14.60),
    "boracay": ("Boracay", 121.93, 11.97),
    "sanluis": ("San Luis", 120.79, 15.04),
    "elnido": ("El Nido", 119.40, 11.18),
    "sabang": ("Sabang", 118.90, 10.20),
}
# Legs in travel order: (from, to, mode, chapter number it leads into).
LEGS = [
    ("manila", "boracay", "plane", 2),
    ("boracay", "manila", "plane", 3),
    ("manila", "sanluis", "road", 3),
    ("manila", "elnido", "plane", 4),
    ("elnido", "sabang", "road", 5),
]


def project(lon: float, lat: float) -> tuple[float, float]:
    return (lon - WEST) * COS * SCALE, (NORTH - lat) * SCALE


def simplify(points: list[tuple[float, float]], tolerance: float) -> list[tuple[float, float]]:
    """Douglas-Peucker in screen units."""
    if len(points) < 3:
        return points
    (x1, y1), (x2, y2) = points[0], points[-1]
    dx, dy = x2 - x1, y2 - y1
    norm = math.hypot(dx, dy) or 1e-9
    worst, index = 0.0, 0
    for i in range(1, len(points) - 1):
        x, y = points[i]
        distance = abs(dy * x - dx * y + x2 * y1 - y2 * x1) / norm if norm > 1e-9 else math.hypot(x - x1, y - y1)
        if distance > worst:
            worst, index = distance, i
    if worst <= tolerance:
        return [points[0], points[-1]]
    return simplify(points[:index + 1], tolerance)[:-1] + simplify(points[index:], tolerance)


def area(points: list[tuple[float, float]]) -> float:
    return abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1]))) / 2


def main() -> None:
    geometry = json.loads(Path(sys.argv[1]).read_text())
    paths = []
    for polygon in geometry["coordinates"]:
        ring = [project(lon, lat) for lon, lat in polygon[0]]
        if area(ring) < 6:  # specks smaller than a few pixels
            continue
        ring = simplify(ring, 0.8)
        if len(ring) < 4:
            continue
        paths.append("M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in ring) + "Z")
    places = {key: {"name": name, "xy": [round(v, 1) for v in project(lon, lat)]}
              for key, (name, lon, lat) in PLACES.items()}
    data = {"width": WIDTH, "height": HEIGHT, "land": "".join(paths), "places": places,
            "legs": [{"from": a, "to": b, "mode": mode, "chapter": chapter} for a, b, mode, chapter in LEGS]}
    OUT.write_text(json.dumps(data, separators=(",", ":")))
    print(f"{WIDTH}x{HEIGHT}, {len(paths)} islands, {len(data['land']) / 1024:.0f} KiB of path data")


if __name__ == "__main__":
    main()
