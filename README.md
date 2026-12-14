# Do rain days lost at weather stations dry out gridded precipitation?

**Autor:** Marcos Elías Gómez Osorio (investigador independiente, Barranquilla, Colombia; Ingeniería de Sistemas)

Draft paper: [`paper/paper.pdf`](paper/paper.pdf). Plan with dated amendments (Spanish): [`docs/plan_investigacion.md`](docs/plan_investigacion.md).

CHIRPS and GPCC show no detectable average drying at GSOD stations that lose rain days. CPC Unified has severe drops
more often at those stations. The test that they begin with the loss is borderline (6.6 points, 95 % interval 0.1 to
13.7), so that link is not claimed.

## Rebuild the results (no download, a few minutes)
Requires [uv](https://docs.astral.sh/uv/). From the repository root, in this order:

```bash
uv sync --locked
uv run --locked python src/analyze_grid.py            # average changes, placebo, rings
uv run --locked python src/analyze_inputs.py          # what CHIRPS ingests and keeps
uv run --locked python src/analyze_era5.py            # second reference
uv run --locked python src/analyze_gauges.py          # independent gauges
uv run --locked python src/analyze_tail.py            # severe drops, 2019 baseline
uv run --locked python src/analyze_drought.py         # drought categories
uv run --locked python src/analyze_decisive.py        # severe drops before and after the loss
uv run --locked python src/analyze_within_country.py
uv run --locked python src/analyze_stratum_rule.py
uv run --locked python src/paper_numbers.py           # numbers quoted in the text
uv run --locked python paper/figs/make_figures.py
cd paper && tectonic paper.tex
```

## Extract the inputs again (about 90 GB of downloads, several hours)
`src/make_stations.py <mask>`, `extract_grids.py`, `extract_inputs.py`, `extract_gauge_products.py`, `extract_era5.py
2016,2017,2018,2019,2023,2024`, `extract_cpc_history.py`. Keep `extract_grids.py` at 1 or 2 workers: the CHIRPS server
stopped answering once during a run with 5.

| Path | What it is |
|---|---|
| `data/processed/` | Mask, stations, sampled grids (cell and ring means), CHIRPS station inputs, gauges |
| `results/` | Every table; `results/interim_2023/` is the result seen before 2024 was computed |
| `pilot/` | Feasibility check made before the plan |

## Licences and data sources
Intended licences, to be added as files on publication: MIT for the code, CC BY 4.0 for text, figures and result tables.
Sources: CHIRPS and CHIRP (Climate Hazards Center, UC Santa Barbara), CPC Unified (NOAA PSL), GPCC Monitoring Product
v2022 (Deutscher Wetterdienst), ERA5 (public NSF NCAR copy). Contains modified Copernicus Climate Change Service
information (2026); neither the European Commission nor ECMWF is responsible for any use of it.
