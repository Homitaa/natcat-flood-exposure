"""
Generate a synthetic but realistic demo dataset for flood exposure analysis.

Creates:
  data/buildings.geojson        insured building portfolio (points)
  data/flood_zone_hq100.geojson flood hazard zone for a 100 year event
  data/flood_zone_hq200.geojson flood hazard zone for a 200 year event

The geometry mimics a river valley: a meandering river with towns on both
banks. Water depth inside each hazard zone decreases with distance from
the river centerline. All data is synthetic and for demonstration only.
"""

import numpy as np
import geopandas as gpd
from shapely.geometry import Point, LineString

RNG = np.random.default_rng(42)

# Local metric CRS (meters), abstract demo area
CRS = "EPSG:32632"

N_BUILDINGS = 5000
AREA_SIZE = 20000  # 20 km x 20 km

OCCUPANCY_TYPES = {
    "residential": {"share": 0.70, "tsi_mean": 350_000, "tsi_sigma": 0.45},
    "commercial":  {"share": 0.20, "tsi_mean": 1_200_000, "tsi_sigma": 0.60},
    "industrial":  {"share": 0.10, "tsi_mean": 4_500_000, "tsi_sigma": 0.70},
}


def make_river() -> LineString:
    """A meandering river crossing the area from west to east."""
    x = np.linspace(0, AREA_SIZE, 200)
    y = AREA_SIZE / 2 + 2500 * np.sin(x / 3000) + 1200 * np.sin(x / 900 + 1.3)
    return LineString(np.column_stack([x, y]))


def make_buildings(river: LineString) -> gpd.GeoDataFrame:
    """Buildings cluster in towns near the river, as in real valleys."""
    town_centers = []
    for frac in [0.15, 0.38, 0.62, 0.85]:
        pt = river.interpolate(frac, normalized=True)
        side = RNG.choice([-1, 1])
        town_centers.append((pt.x, pt.y + side * RNG.uniform(700, 2400)))

    records = []
    occ_names = list(OCCUPANCY_TYPES)
    occ_probs = [OCCUPANCY_TYPES[o]["share"] for o in occ_names]

    for i in range(N_BUILDINGS):
        if RNG.random() < 0.8:  # 80 percent of buildings in towns
            cx, cy = town_centers[RNG.integers(len(town_centers))]
            x = RNG.normal(cx, 900)
            y = RNG.normal(cy, 900)
        else:  # scattered rural buildings
            x = RNG.uniform(0, AREA_SIZE)
            y = RNG.uniform(0, AREA_SIZE)

        occ = RNG.choice(occ_names, p=occ_probs)
        p = OCCUPANCY_TYPES[occ]
        tsi = float(RNG.lognormal(np.log(p["tsi_mean"]), p["tsi_sigma"]))

        records.append({
            "building_id": f"B{i:05d}",
            "occupancy": occ,
            "total_sum_insured": round(tsi, 0),
            "geometry": Point(x, y),
        })

    return gpd.GeoDataFrame(records, crs=CRS)


def make_flood_zone(river: LineString, width: float) -> gpd.GeoDataFrame:
    """Flood zone as a buffer around the river."""
    zone = river.buffer(width)
    return gpd.GeoDataFrame(
        [{"scenario": f"buffer_{int(width)}m", "zone_width_m": width,
          "geometry": zone}], crs=CRS
    )


def main() -> None:
    river = make_river()

    buildings = make_buildings(river)
    # distance to river drives water depth later
    buildings["dist_to_river_m"] = buildings.geometry.distance(river).round(1)
    buildings.to_file("data/buildings.geojson", driver="GeoJSON")

    hq100 = make_flood_zone(river, width=900)
    hq100["scenario"] = "HQ100"
    hq100["max_depth_m"] = 2.5
    hq100.to_file("data/flood_zone_hq100.geojson", driver="GeoJSON")

    hq200 = make_flood_zone(river, width=1400)
    hq200["scenario"] = "HQ200"
    hq200["max_depth_m"] = 3.5
    hq200.to_file("data/flood_zone_hq200.geojson", driver="GeoJSON")

    print(f"Generated {len(buildings)} buildings and 2 flood scenarios.")


if __name__ == "__main__":
    main()
