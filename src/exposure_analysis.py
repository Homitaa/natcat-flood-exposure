"""
Flood exposure and scenario loss analysis.

Workflow (the classic NatCat chain):
  Hazard        flood zones per return period, water depth model
  Exposure      insured buildings with total sum insured (TSI)
  Vulnerability depth damage curves per occupancy type
  Loss          building level and portfolio level scenario losses

Creates:
  outputs/building_losses_<scenario>.csv
  outputs/scenario_summary.csv
"""

import geopandas as gpd
import numpy as np
import pandas as pd

SCENARIOS = {
    "HQ100": "data/flood_zone_hq100.geojson",
    "HQ200": "data/flood_zone_hq200.geojson",
}

# Simplified depth damage curves: damage ratio at given water depth (m).
# Shapes follow the general form of published curves (e.g. JRC global
# flood depth damage functions) but values here are illustrative.
DAMAGE_CURVES = {
    "residential": {"depths": [0, 0.5, 1, 2, 3, 4], "ratios": [0, 0.20, 0.35, 0.55, 0.70, 0.80]},
    "commercial":  {"depths": [0, 0.5, 1, 2, 3, 4], "ratios": [0, 0.25, 0.40, 0.60, 0.75, 0.85]},
    "industrial":  {"depths": [0, 0.5, 1, 2, 3, 4], "ratios": [0, 0.15, 0.30, 0.50, 0.65, 0.78]},
}


def water_depth(dist_to_river: pd.Series, zone_width: float,
                max_depth: float) -> pd.Series:
    """Linear depth model: max depth at the river, zero at the zone edge."""
    depth = max_depth * (1 - dist_to_river / zone_width)
    return depth.clip(lower=0)


def damage_ratio(occupancy: pd.Series, depth: pd.Series) -> pd.Series:
    """Interpolate the depth damage curve per occupancy type."""
    out = pd.Series(0.0, index=depth.index)
    for occ, curve in DAMAGE_CURVES.items():
        mask = occupancy == occ
        out[mask] = np.interp(depth[mask], curve["depths"], curve["ratios"])
    return out


def run_scenario(buildings: gpd.GeoDataFrame, scenario: str,
                 zone_path: str) -> dict:
    zone = gpd.read_file(zone_path)
    zone_width = float(zone["zone_width_m"].iloc[0])
    max_depth = float(zone["max_depth_m"].iloc[0])

    # Spatial join: which buildings are inside the hazard footprint
    affected = gpd.sjoin(buildings, zone[["geometry"]], predicate="within")
    affected = affected.drop(columns="index_right").copy()

    affected["water_depth_m"] = water_depth(
        affected["dist_to_river_m"], zone_width, max_depth).round(2)
    affected["damage_ratio"] = damage_ratio(
        affected["occupancy"], affected["water_depth_m"]).round(3)
    affected["expected_loss"] = (
        affected["total_sum_insured"] * affected["damage_ratio"]).round(0)

    cols = ["building_id", "occupancy", "total_sum_insured",
            "dist_to_river_m", "water_depth_m", "damage_ratio",
            "expected_loss"]
    affected[cols].to_csv(
        f"outputs/building_losses_{scenario}.csv", index=False)

    total_tsi = buildings["total_sum_insured"].sum()
    return {
        "scenario": scenario,
        "n_buildings_total": len(buildings),
        "n_buildings_affected": len(affected),
        "share_affected_pct": round(100 * len(affected) / len(buildings), 1),
        "tsi_total_mio": round(total_tsi / 1e6, 1),
        "tsi_affected_mio": round(affected["total_sum_insured"].sum() / 1e6, 1),
        "scenario_loss_mio": round(affected["expected_loss"].sum() / 1e6, 1),
        "loss_to_tsi_pct": round(
            100 * affected["expected_loss"].sum() / total_tsi, 2),
    }


def main() -> None:
    buildings = gpd.read_file("data/buildings.geojson")

    results = [run_scenario(buildings, name, path)
               for name, path in SCENARIOS.items()]

    summary = pd.DataFrame(results)
    summary.to_csv("outputs/scenario_summary.csv", index=False)
    print("Scenario summary:")
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
