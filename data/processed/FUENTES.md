# Sources of the processed data

Accessed 14 December 2026. Raw downloads are not redistributed; `data/raw/SOURCES.md` lists their addresses.

| File | Source and transformation | Terms |
|---|---|---|
| `station_year_mask.csv` | Copied from the previous study, doi:10.5281/zenodo.25078665 | CC BY 4.0 |
| `stations.csv` | Stations of the mask tested at least once (`src/make_stations.py`) | CC BY 4.0 |
| `gauge_pairs.csv` | Copied from the previous study: annual gauge and GSOD totals at matched stations | CC BY 4.0, except values derived from ECA&D series, which are for non-commercial research and education only |
| `grid_samples/*.npy` | CHIRPS and CHIRP v2 and v3 monthly grids (Climate Hazards Center, UC Santa Barbara) sampled at the cell of each station, with means in rings of 0-10, 10-25, 25-50, 50-100 and 100-150 km (`src/extract_grids.py`) | Terms of the Climate Hazards Center; CHIRPS v3 is CC BY 4.0 |
| `chirps_inputs.csv.gz` | Station values that the Climate Hazards Center publishes as inputs of CHIRPS, within 5 km of the stations of the mask (`src/extract_inputs.py`). The `source` column names the original provider | Published by the Climate Hazards Center as non-proprietary; each provider keeps its own terms |
| `chirps_used.csv.gz` | Lists of stations used in the CHIRPS blend, matched in the same way | Same |
| `gauge_products.npz`, `cpc_years/`, `cpc_1991_2024.npz` | CPC Unified (NOAA PSL) monthly totals from daily grids, and GPCC Monitoring Product v2022 (Deutscher Wetterdienst), at the cell of each station | NOAA data are public; GPCC under the terms of Deutscher Wetterdienst, with attribution |
| `era5_samples/*.npy` | ERA5 monthly precipitation from the public NSF NCAR copy on S3 (`src/extract_era5.py`) | Copernicus licence, with the notice in the README |
