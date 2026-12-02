"""Unit tests for the data_processing nodes."""

from pathlib import Path

import pandas as pd
import pytest
import yaml

from bike_mlops.pipelines.data_processing.nodes import (
    DataValidationError,
    preprocess_hours,
    split_by_year,
    validate_raw_data,
)

PARAMS_FILE = Path(__file__).parents[2] / "conf/base/parameters_data_processing.yml"


@pytest.fixture(scope="module")
def params() -> dict:
    return yaml.safe_load(PARAMS_FILE.read_text())["data_processing"]


@pytest.fixture
def raw_df() -> pd.DataFrame:
    """Four valid rows in the hour.csv schema: two in 2011, two in 2012."""
    return pd.DataFrame(
        {
            "instant": [1, 2, 3, 4],
            "dteday": ["2011-01-01", "2011-01-01", "2012-06-15", "2012-06-15"],
            "season": [1, 1, 2, 2],
            "yr": [0, 0, 1, 1],
            "mnth": [1, 1, 6, 6],
            "hr": [1, 0, 0, 23],
            "holiday": [0, 0, 0, 0],
            "weekday": [6, 6, 5, 5],
            "workingday": [0, 0, 1, 1],
            "weathersit": [1, 1, 2, 3],
            "temp": [0.24, 0.22, 0.0, 1.0],
            "atemp": [0.29, 0.27, 0.5, 0.6],
            "hum": [0.81, 0.80, 0.5, 0.4],
            "windspeed": [0.0, 0.0, 0.1, 0.2],
            "casual": [8, 3, 10, 20],
            "registered": [32, 13, 90, 180],
            "cnt": [40, 16, 100, 200],
        }
    )


# --- validate_raw_data ------------------------------------------------------


def test_valid_data_passes_unchanged(raw_df, params):
    out = validate_raw_data(raw_df, params["validation"])
    pd.testing.assert_frame_equal(out, raw_df)


def test_boundary_values_are_accepted(raw_df, params):
    """hr=0/23 and temp=0.0/1.0 are the inclusive edges of the allowed range."""
    raw_df["hr"] = [0, 23, 0, 23]
    raw_df["temp"] = [0.0, 1.0, 0.0, 1.0]
    validate_raw_data(raw_df, params["validation"])


@pytest.mark.parametrize(
    ("column", "bad_value"),
    [
        ("hr", 24),
        ("hr", -1),
        ("temp", 1.01),
        ("temp", -0.01),
        ("season", 5),
        ("cnt", -1),
    ],
)
def test_value_just_outside_range_fails(raw_df, params, column, bad_value):
    raw_df.loc[2, column] = bad_value
    with pytest.raises(DataValidationError, match=f"column '{column}' has 1 value"):
        validate_raw_data(raw_df, params["validation"])


def test_missing_column_fails_with_clear_message(raw_df, params):
    expected = r"missing required columns: \['cnt'\]"
    with pytest.raises(DataValidationError, match=expected):
        validate_raw_data(raw_df.drop(columns="cnt"), params["validation"])


def test_null_values_fail(raw_df, params):
    raw_df.loc[0, "hum"] = None
    with pytest.raises(DataValidationError, match="'hum' has 1 missing value"):
        validate_raw_data(raw_df, params["validation"])


def test_non_numeric_value_fails(raw_df, params):
    raw_df["hr"] = raw_df["hr"].astype(object)
    raw_df.loc[0, "hr"] = "noon"
    with pytest.raises(DataValidationError, match="'hr' has 1 non-numeric"):
        validate_raw_data(raw_df, params["validation"])


def test_invalid_date_fails(raw_df, params):
    raw_df.loc[0, "dteday"] = "not-a-date"
    with pytest.raises(DataValidationError, match="'dteday' has 1 value"):
        validate_raw_data(raw_df, params["validation"])


def test_all_errors_reported_together(raw_df, params):
    raw_df.loc[0, "hr"] = 99
    raw_df.loc[1, "temp"] = 5.0
    with pytest.raises(DataValidationError) as exc:
        validate_raw_data(raw_df, params["validation"])
    assert "'hr'" in str(exc.value) and "'temp'" in str(exc.value)


# --- preprocess_hours -------------------------------------------------------


def test_preprocess_drops_leakage_columns(raw_df, params):
    out = preprocess_hours(raw_df, params["leakage_columns"])
    for col in ("instant", "casual", "registered"):
        assert col not in out.columns
    assert "cnt" in out.columns


def test_preprocess_parses_dates_and_sorts(raw_df, params):
    out = preprocess_hours(raw_df, params["leakage_columns"])
    assert pd.api.types.is_datetime64_any_dtype(out["dteday"])
    # rows 0 and 1 were in hr order 1, 0 -> must come out sorted
    assert out["hr"].tolist() == [0, 1, 0, 23]


def test_preprocess_does_not_mutate_input(raw_df, params):
    before = raw_df.copy()
    preprocess_hours(raw_df, params["leakage_columns"])
    pd.testing.assert_frame_equal(raw_df, before)


# --- split_by_year ----------------------------------------------------------


def test_split_by_year(raw_df, params):
    df = preprocess_hours(raw_df, params["leakage_columns"])
    train, prod = split_by_year(df, 2011, 2012)
    assert len(train) == 2 and len(prod) == 2
    assert (train["dteday"].dt.year == 2011).all()
    assert (prod["dteday"].dt.year == 2012).all()
    assert (train["yr"] == 0).all() and (prod["yr"] == 1).all()


def test_split_fails_when_year_missing(raw_df, params):
    df = preprocess_hours(raw_df, params["leakage_columns"])
    expected = "no rows found for production_year=2013"
    with pytest.raises(DataValidationError, match=expected):
        split_by_year(df, 2011, 2013)
