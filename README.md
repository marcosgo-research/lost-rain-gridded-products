# Do rain days lost at weather stations dry out gridded precipitation?

**Autor:** Marcos Elías Gómez Osorio (investigador independiente, Barranquilla, Colombia; Ingeniería de Sistemas)

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25220557.svg)](https://doi.org/10.5281/zenodo.25220557)

Paper (preprint): [`paper/paper.pdf`](paper/paper.pdf). Plan with dated amendments (Spanish): [`docs/plan_investigacion.md`](docs/plan_investigacion.md).

CHIRPS and GPCC show no detectable average drying at GSOD stations that lose rain days (CHIRPS uses about half of them). CPC Unified has severe drops
more often at those stations. The test that they begin with the loss is borderline (6.6 points, 95 % interval 0.1 to
13.7), so that link is not claimed.

## Rebuild the results (no download, about 10 minutes)
Requires [uv](https://docs.astral.sh/uv/) and, for the PDF, [tectonic](https://tectonic-typesetting.github.io/). From the repository root, in this order:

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
uv run --locked python src/paper_checks.py            # checks added after the second review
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
Code: MIT ([`LICENSE-CODE`](LICENSE-CODE)). Text, figures and result tables: CC BY 4.0 ([`LICENSE-TEXT`](LICENSE-TEXT)), except
`data/processed/gauge_pairs.csv`, `results/grid/gauge_pairs_products.csv` and `results/grid/severe_vs_gauge.csv`: they hold
values derived from ECA&D, for non-commercial research and education only. Terms per file: [`FUENTES.md`](data/processed/FUENTES.md).
`paper/figs/orx_figstyle.py` comes from [OpenResearch](https://github.com/alphaXiv/OpenResearch) (MIT, © alphaXiv).
Sources: CHIRPS and CHIRP (Climate Hazards Center, UC Santa Barbara), CPC Unified (NOAA PSL), GPCC Monitoring Product
v2022 (Deutscher Wetterdienst), ERA5 (public NSF NCAR copy), and gauges from ECA&D (Klein Tank et al., 2002, doi:10.1002/joc.773), Environment and
Climate Change Canada, Dirección Meteorológica de Chile, SMN Mexico and GHCN-Daily. Contains modified Copernicus Climate Change Service
information (2026); neither the European Commission nor ECMWF is responsible for any use of it.

## How to cite
Gómez Osorio, M. E. (2026). *Do rain days lost at weather stations dry out gridded precipitation? A test on CHIRPS, GPCC and
CPC Unified* (v1.0) [Data, code and preprint]. Zenodo. https://doi.org/10.5281/zenodo.25220557

Machine-readable metadata: [`CITATION.cff`](CITATION.cff).
