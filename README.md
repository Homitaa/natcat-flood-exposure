# NatCat Flood Exposure Analysis

A compact, fully reproducible flood exposure and scenario loss workflow, built to demonstrate the core analysis chain used in natural catastrophe (NatCat) reinsurance:

**Hazard** (flood zones per return period) -> **Exposure** (insured building portfolio) -> **Vulnerability** (depth damage curves) -> **Loss** (building and portfolio level scenario losses)

I am a hydrogeologist (Dr. rer. nat., Ruhr University Bochum) with an applied background in rainfall runoff modelling, flood analysis and GIS. This project translates that hydrological background into the data and modelling perspective of a reinsurance NatCat team.

## What it does

1. **Synthetic portfolio and hazard generation** (`src/generate_data.py`)
   Creates 5,000 insured buildings (residential, commercial, industrial) clustered in towns along a meandering river, plus two flood hazard zones representing a 100 year (HQ100) and a 200 year (HQ200) event. All data is synthetic and clearly labelled as such; the spatial structure mimics a real river valley.

2. **SQL portfolio database and data quality checks** (`src/build_database.py`)
   Loads the portfolio into SQLite, runs data quality checks (duplicate IDs, non positive sums insured, missing occupancy) and produces an exposure summary by occupancy type and distance band to the river, entirely in SQL.

3. **Spatial exposure and scenario loss analysis** (`src/exposure_analysis.py`)
   Spatial join of buildings against hazard footprints (GeoPandas), a simple water depth model, depth damage curves per occupancy type (shapes following published JRC style functions, values illustrative) and expected loss per building. Results are aggregated to portfolio level per scenario, including affected share of total sum insured and loss to TSI ratio.

4. **Figures** (`src/make_figures.py`)
   An exposure map (portfolio, hazard zones, affected buildings) and loss charts (loss per scenario, loss by occupancy).

## Example results

![Exposure map](outputs/exposure_map.png)

![Loss summary](outputs/loss_summary.png)

## How to run

```bash
pip install -r requirements.txt
python run_all.py
```

All results (database, CSV tables, figures) are written to `outputs/`.

## Limitations, honestly stated

This is a methods demonstration, not a loss model. The hazard footprints are geometric buffers rather than hydraulic model output, the depth model is linear, damage curve values are illustrative, and there is no event set, so no exceedance probability curve or PML can be derived. Each of these simplifications marks exactly the place where professional NatCat models (hydraulic 2D modelling, calibrated vulnerability functions, stochastic event sets) do the real work. The purpose here is to show that I understand the structure of that chain and can implement it cleanly in Python, SQL and GIS.

## Stack

Python (pandas, GeoPandas, NumPy, Matplotlib), SQLite, GeoJSON.
