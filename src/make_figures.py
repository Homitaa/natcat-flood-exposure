"""
Create the two figures shown in the README.

  outputs/exposure_map.png   portfolio, flood zones, affected buildings
  outputs/loss_summary.png   scenario losses and loss by occupancy
"""

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import Patch
from matplotlib.lines import Line2D

plt.rcParams.update({"font.size": 9, "figure.dpi": 150})


def exposure_map() -> None:
    buildings = gpd.read_file("data/buildings.geojson")
    hq100 = gpd.read_file("data/flood_zone_hq100.geojson")
    hq200 = gpd.read_file("data/flood_zone_hq200.geojson")
    losses = pd.read_csv("outputs/building_losses_HQ200.csv")
    affected_ids = set(losses["building_id"])
    buildings["affected"] = buildings["building_id"].isin(affected_ids)

    fig, ax = plt.subplots(figsize=(8, 7))
    hq200.plot(ax=ax, color="#9ecae1", alpha=0.6)
    hq100.plot(ax=ax, color="#3182bd", alpha=0.5)

    safe = buildings[~buildings["affected"]]
    hit = buildings[buildings["affected"]]
    ax.scatter(safe.geometry.x, safe.geometry.y, s=2, c="#bdbdbd")
    ax.scatter(hit.geometry.x, hit.geometry.y, s=4, c="#de2d26")

    handles = [
        Patch(facecolor="#9ecae1", alpha=0.6, label="HQ200 zone"),
        Patch(facecolor="#3182bd", alpha=0.5, label="HQ100 zone"),
        Line2D([], [], marker="o", ls="", color="#bdbdbd", markersize=4,
               label=f"not affected (n={len(safe)})"),
        Line2D([], [], marker="o", ls="", color="#de2d26", markersize=4,
               label=f"affected in HQ200 (n={len(hit)})"),
    ]

    ax.set_title("Insured portfolio and flood hazard zones (synthetic demo)")
    ax.set_xlabel("Easting (m)")
    ax.set_ylabel("Northing (m)")
    ax.legend(handles=handles, loc="upper right")
    ax.set_aspect("equal")
    fig.tight_layout()
    fig.savefig("outputs/exposure_map.png")
    plt.close(fig)


def loss_summary() -> None:
    summary = pd.read_csv("outputs/scenario_summary.csv")
    l100 = pd.read_csv("outputs/building_losses_HQ100.csv")
    l200 = pd.read_csv("outputs/building_losses_HQ200.csv")

    fig, axes = plt.subplots(1, 2, figsize=(9, 3.8))

    axes[0].bar(summary["scenario"], summary["scenario_loss_mio"],
                color=["#6baed6", "#2171b5"])
    axes[0].set_ylabel("Scenario loss (EUR million)")
    axes[0].set_title("Portfolio loss per scenario")
    for i, row in summary.iterrows():
        axes[0].text(i, row["scenario_loss_mio"], f'{row["scenario_loss_mio"]:.0f}',
                     ha="center", va="bottom")

    by_occ = pd.DataFrame({
        "HQ100": l100.groupby("occupancy")["expected_loss"].sum() / 1e6,
        "HQ200": l200.groupby("occupancy")["expected_loss"].sum() / 1e6,
    })
    by_occ.plot.bar(ax=axes[1], color=["#6baed6", "#2171b5"])
    axes[1].set_ylabel("Loss (EUR million)")
    axes[1].set_title("Loss by occupancy type")
    axes[1].tick_params(axis="x", rotation=0)

    fig.tight_layout()
    fig.savefig("outputs/loss_summary.png")
    plt.close(fig)


if __name__ == "__main__":
    exposure_map()
    loss_summary()
    print("Figures written to outputs/.")
