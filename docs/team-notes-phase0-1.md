# Notes for the team: Phase 0 + Phase 1 (Derya)

Phase 0 (setup) and Phase 1 (data) are done. This is what you need to know to build
on them.

## PRs and merge order

- **Phase 0:** branch `feat/phase0-uv-kedro-skeleton` (uv project + Kedro skeleton).
  Please review and merge this first: everyone builds on it.
- **Phase 1:** branch `feat/phase1-data-pipeline` (DVC + B2 remote, `data_processing`
  pipeline, validation, tests). It is built on top of Phase 0, so it goes in after
  Phase 0 is merged.

## Getting started (everyone)

```bash
git clone https://github.com/CnSltk/Bike_Sharing_Demand_ASI_Project.git
cd Bike_Sharing_Demand_ASI_Project
uv sync --frozen
```

Then, to get the data:

1. Ask me for the Backblaze B2 key. I'll send it privately. **Never paste it in
   issues, PRs, commits or group chats.**
2. Save it locally (it goes into `.dvc/config.local`, which git ignores):

   ```bash
   uv run dvc remote modify origin --local access_key_id <keyID>
   uv run dvc remote modify origin --local secret_access_key <applicationKey>
   ```

3. Download the data and run the pipeline:

   ```bash
   uv run dvc pull
   uv run kedro run
   uv run pytest
   ```

Always run commands from the project folder with `uv run ...`. You don't need to
install DVC or Kedro yourself.

**Can someone test `dvc pull` on their machine and tell me if it worked?** I need it
for my evidence file.

## Things to know

- **Python 3.12**, pinned in `.python-version`. uv installs it for you.
- **Kedro is pinned to 1.7.x.** Kedro 1.8.0 crashes on every `kedro run` because of a
  bug with omegaconf. Please don't upgrade it.
- **Adding a package:** `uv add <package>` (or `uv add --dev <package>`), then commit
  both `pyproject.toml` and `uv.lock`. Otherwise `uv sync --frozen` fails in CI.
- **Never commit** data files, `.dvc/config.local`, `conf/local/` or `.env`. The
  `.gitignore` already blocks them.

## What the data pipeline produces

`uv run kedro run --pipeline data_processing` runs these nodes:

1. `validate_raw_data_node` checks columns, missing values, dates and ranges (e.g.
   `hr` 0–23, `temp` 0–1). It stops the pipeline with one clear error listing every
   problem.
2. `preprocess_hours_node` drops `instant`, `casual` and `registered`. **`casual` +
   `registered` = `cnt`, so they leak the target. Never use them as features.**
3. `split_by_year_node` splits by year.

Outputs, registered in `conf/base/catalog.yml`:

| Dataset | File | Rows |
|---------|------|------|
| `train_2011` | `data/05_model_input/train_2011.parquet` | 8,645 |
| `production_2012` | `data/05_model_input/production_2012.parquet` | 8,734 |

Columns in both: `dteday` (datetime), `season`, `yr`, `mnth`, `hr`, `holiday`,
`weekday`, `workingday`, `weathersit`, `temp`, `atemp`, `hum`, `windspeed`, and the
target `cnt`.

Parameters (years, leakage columns, validation ranges) are in
`conf/base/parameters_data_processing.yml`.

## Notes per person

**Can**
- I added a basic `[tool.pytest.ini_options]` in `pyproject.toml` and `ruff` as a dev
  dependency, because my tests needed them. You own the ruff/pytest setup, so feel
  free to change or replace them. My code passes `ruff check --select E,F,I,UP,B`
  with the default line length (88).
- The `tests/unit/` and `tests/integration/` folders already exist.
- For CI `dvc pull` (my task 9, with you), please add two GitHub secrets: `B2_KEY_ID`
  and `B2_APPLICATION_KEY`. I'll send you the values privately. CI will pass them to
  DVC as `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY`.

**Yankı**
- Use `train_2011` from the catalog as your training input. Do your own train/test
  split inside 2011.
- Use `production_2012` for the monthly monitoring batches.
- For the leakage regression test: the feature list must never contain `casual` or
  `registered`.
- For your MLflow DVC data tag, use the md5 hash in `data/01_raw/hour.csv.dvc`.

**Mustafa**
- The validation ranges in `conf/base/parameters_data_processing.yml` can be your
  reference for the Pydantic request schema (e.g. `hr` 0–23, `season` 1–4,
  `weathersit` 1–4, `temp`/`atemp`/`hum`/`windspeed` 0–1).
- The model input columns are the ones listed above, minus `cnt`. Whether `dteday`
  is used is Yankı's choice.
- In the Dockerfile, use `uv sync --frozen` so the image uses the locked versions.

## Data source and license

UCI Bike Sharing Dataset (`hour.csv`), CC BY 4.0. The source and citation are in the
README.
