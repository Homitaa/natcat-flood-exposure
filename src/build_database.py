"""
Load the building portfolio into a SQLite database and run SQL based
exposure summaries. Demonstrates the database side of a typical NatCat
data workflow: portfolio tables, aggregation queries, data quality checks.

Creates:
  outputs/portfolio.db
  outputs/sql_exposure_summary.csv
"""

import sqlite3

import geopandas as gpd
import pandas as pd

DB_PATH = "outputs/portfolio.db"


def load_portfolio() -> pd.DataFrame:
    gdf = gpd.read_file("data/buildings.geojson")
    df = pd.DataFrame({
        "building_id": gdf["building_id"],
        "occupancy": gdf["occupancy"],
        "total_sum_insured": gdf["total_sum_insured"],
        "dist_to_river_m": gdf["dist_to_river_m"],
        "x": gdf.geometry.x,
        "y": gdf.geometry.y,
    })
    return df


def main() -> None:
    df = load_portfolio()

    con = sqlite3.connect(DB_PATH)
    df.to_sql("buildings", con, if_exists="replace", index=False)

    # Data quality checks, the unglamorous core of real portfolio work
    checks = {
        "n_rows": "SELECT COUNT(*) FROM buildings",
        "n_duplicate_ids": """
            SELECT COUNT(*) FROM (
                SELECT building_id FROM buildings
                GROUP BY building_id HAVING COUNT(*) > 1
            )""",
        "n_nonpositive_tsi":
            "SELECT COUNT(*) FROM buildings WHERE total_sum_insured <= 0",
        "n_null_occupancy": """
            SELECT COUNT(*) FROM buildings
            WHERE occupancy IS NULL OR occupancy = ''""",
    }
    print("Data quality checks:")
    for name, sql in checks.items():
        value = con.execute(sql).fetchone()[0]
        print(f"  {name}: {value}")

    # Exposure summary by occupancy and by distance band
    summary = pd.read_sql_query(
        """
        SELECT
            occupancy,
            CASE
                WHEN dist_to_river_m < 500  THEN 'a: < 500 m'
                WHEN dist_to_river_m < 1000 THEN 'b: 500 to 1000 m'
                WHEN dist_to_river_m < 2000 THEN 'c: 1000 to 2000 m'
                ELSE 'd: > 2000 m'
            END AS river_distance_band,
            COUNT(*)                    AS n_buildings,
            ROUND(SUM(total_sum_insured) / 1e6, 1) AS tsi_mio,
            ROUND(AVG(total_sum_insured) / 1e3, 0) AS avg_tsi_k
        FROM buildings
        GROUP BY occupancy, river_distance_band
        ORDER BY occupancy, river_distance_band
        """,
        con,
    )
    summary.to_csv("outputs/sql_exposure_summary.csv", index=False)
    con.close()

    print("\nExposure by occupancy and river distance band:")
    print(summary.to_string(index=False))


if __name__ == "__main__":
    main()
