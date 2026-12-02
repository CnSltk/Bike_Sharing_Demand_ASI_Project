# Bike Sharing Demand — MLOps project

Predict hourly bike rental demand (UCI Bike Sharing dataset). We train on 2011 and
treat 2012 as "production" data, and build the full MLOps lifecycle around it:
uv + DVC, Kedro, MLflow + quality gate, FastAPI + Docker, GitHub Actions,
Kubeflow and Evidently drift monitoring.

## Setup

Prerequisites: [uv](https://docs.astral.sh/uv/getting-started/installation/) and git.
uv installs the right Python (3.12, see `.python-version`) for you.

```bash
git clone https://github.com/CnSltk/Bike_Sharing_Demand_ASI_Project.git
cd Bike_Sharing_Demand_ASI_Project
uv sync --frozen          # creates .venv from uv.lock, exactly reproducible
uv run kedro registry list
```

## Data (DVC)

The raw data `data/01_raw/hour.csv` is versioned with [DVC](https://dvc.org): git only
stores the small pointer file `data/01_raw/hour.csv.dvc` (md5 hash + size); the CSV
itself lives in the DVC remote.

The DVC remote is a private [Backblaze B2](https://www.backblaze.com/cloud-storage)
bucket, accessed through B2's S3-compatible API (remote `origin` in `.dvc/config`).
Reading and writing needs the team's B2 application key, which you get from Derya
privately (never via the repo, issues or chat logs).

**One-time setup (each team member):**

1. Store the key **locally only**. These commands write to `.dvc/config.local`,
   which is git-ignored, so the key never ends up in the repo:

   ```bash
   uv run dvc remote modify origin --local access_key_id <B2 keyID>
   uv run dvc remote modify origin --local secret_access_key <B2 applicationKey>
   ```

   (Alternative: export `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` in your shell.)

2. Download the data:

   ```bash
   uv run dvc pull           # downloads data/01_raw/hour.csv
   ```

**Changing the data:** edit/replace the file, then

```bash
uv run dvc add data/01_raw/hour.csv   # updates the .dvc pointer (new md5)
uv run dvc push                       # uploads the new version to B2
git add data/01_raw/hour.csv.dvc && git commit -m "Update data"
```

In CI the key comes from the GitHub secrets `B2_KEY_ID` and `B2_APPLICATION_KEY`,
exposed to DVC as `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY`. It is never
committed or printed.

### Source and license

- **Dataset:** Bike Sharing Dataset, UCI Machine Learning Repository,
  <https://archive.ics.uci.edu/dataset/275/bike+sharing+dataset>
  (`hour.csv`: 17,379 hourly records, Capital Bikeshare, Washington D.C., 2011–2012).
- **License:** [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- **Citation:** Fanaee-T, H. & Gama, J. (2013). *Event labeling combining ensemble
  detectors and background knowledge.* Progress in Artificial Intelligence, 2, 113–127.
  <https://doi.org/10.1007/s13748-013-0040-3>

## Pipelines (Kedro)

```bash
uv run kedro run                              # all pipelines
uv run kedro run --pipeline data_processing   # only data processing
```

**`data_processing`** (`src/bike_mlops/pipelines/data_processing/`)

| Node | Input → Output | What it does |
|------|----------------|--------------|
| `validate_raw_data_node` | `hour_raw` → `hour_validated` | Checks required columns, missing values, dates and value ranges (e.g. `hr` 0–23, `temp` 0–1). Fails with one clear message listing every problem. |
| `preprocess_hours_node` | `hour_validated` → `hour_preprocessed` | Drops `instant` (row id) and `casual` + `registered` (**leakage**: they sum to the target `cnt`), parses `dteday`, sorts by time. |
| `split_by_year_node` | `hour_preprocessed` → `train_2011`, `production_2012` | 2011 = training data, 2012 = "production" data for monitoring. |

All datasets are registered in `conf/base/catalog.yml`. Parameters (years, leakage
columns, validation ranges) are in `conf/base/parameters_data_processing.yml`, so
they can be changed without touching code, e.g.:

```bash
uv run kedro run --pipeline data_processing --params "data_processing.train_year=2012,data_processing.production_year=2011"
```

## Tests

```bash
uv run pytest
```

## Dependencies

Add a dependency with `uv add <package>` (or `uv add --dev <package>`) and commit
both `pyproject.toml` and `uv.lock`.

## Project layout

```
conf/base/            # shared config: catalog.yml, parameters*.yml (committed)
conf/local/           # personal config & credentials (git-ignored)
data/                 # data files, versioned with DVC (not git)
src/bike_mlops/       # Kedro package
  pipelines/          # one sub-package per pipeline
tests/unit/           # unit tests
tests/integration/    # integration tests
```
