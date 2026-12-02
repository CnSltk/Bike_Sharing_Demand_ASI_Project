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
