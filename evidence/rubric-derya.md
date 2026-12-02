# Evidence — Derya (Data & pipeline)

Owner of **D1 Reproducibility** and **D3 Kedro pipelines**.
Fill in the links (issues, PRs, CI runs) as they get merged.

| Dim | What | Where | Issue / PR / CI |
|-----|------|-------|-----------------|
| D1 | uv project: `pyproject.toml`, `uv.lock`, `.python-version`; `uv sync --frozen` works on a fresh clone | `pyproject.toml`, `uv.lock` | |
| D3 | Kedro skeleton | `src/bike_mlops/`, `conf/` | |
| D1 | `hour.csv` tracked with DVC, remote set up, source + license note | `data/01_raw/hour.csv.dvc`, `.dvc/config` (Backblaze B2 remote), README "Data (DVC)" | |
| D3 | `data_processing` pipeline: validate → drop leakage → split 2011/2012; all datasets in catalog, params in conf | `src/bike_mlops/pipelines/data_processing/`, `conf/base/catalog.yml`, `conf/base/parameters_data_processing.yml` | |
| D7 | Schema / range validation node with clear error message | `validate_raw_data` in `nodes.py` | |
| D2 | Unit tests for preprocessing incl. boundary cases (`hr`=0/23/24, `temp`=0/1/1.01) | `tests/unit/test_data_processing.py` | |
| D4 | Second candidate model | | |
| D1 | README quick start | `README.md` | |
| D6 | `dvc pull` in CI with GitHub secrets | | |
| D5 | Kubeflow (KFP v2) pipeline compiled, YAML committed | | |

## How I verified it

- Fresh clone → `uv sync --frozen` → `uv run kedro run` succeeds.
- `uv run kedro run --pipeline data_processing`: 17,379 rows validated, 8,645 rows (2011)
  and 8,734 rows (2012); `instant`, `casual`, `registered` are not in the outputs.
- `uv run pytest`: 18 unit tests pass.

## Failure case

Corrupt one value (`hr = 24`, `temp = 1.5`) → the pipeline stops at
`validate_raw_data_node` with:

```
DataValidationError: Raw data validation failed:
  - column 'hr' has 1 value(s) outside [0, 23] (observed min=24, max=24, first bad row index=5)
  - column 'temp' has 1 value(s) outside [0.0, 1.0] (observed min=1.5, max=1.5, first bad row index=9)
```
