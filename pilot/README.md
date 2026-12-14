# Pilot (2026-12-14): do the lost rain days reach gridded products?

Quick feasibility check before choosing the next article. Not a result: three stations and one year.

- `chirps_station_match.py`: matches the tested station-years of the GSOD mask (2019, 2023) by coordinates
  (0.03 degrees) to the station values CHIRPS v2 and v3 publish per month (`monthly_station_data`) and to
  the lists of stations used in the blend (`list_of_stations_used`). Input files: `chirps_urls.txt`
  (downloaded to a scratch folder, 143 MB, not kept here). Output: `out_chirps_station_match.txt`.
- `domain_summary.py`: the same counts inside each CHIRPS domain. Output: `out_domain_summary.txt`.
- `cpc_vs_era5.py`: annual totals 2016-2024 of the CPC Unified gauge analysis (PSL OPeNDAP) and ERA5
  (Open-Meteo archive) at the grid cells of Barranquilla, Samos and Orland. Output: `out_cpc_vs_era5.txt`.

The coordinate match can pick up a neighbouring station; "used" means a station at that location entered
the blend that month, not that the value used was the false one.
