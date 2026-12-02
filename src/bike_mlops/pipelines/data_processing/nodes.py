"""Nodes for the data_processing pipeline.

Pure pandas functions: easy to unit test without Kedro.
"""

from __future__ import annotations

import logging
from typing import Any

import pandas as pd

logger = logging.getLogger(__name__)

DATE_FORMAT = "%Y-%m-%d"


class DataValidationError(ValueError):
    """Raised when the raw data does not match the expected schema or ranges."""


def validate_raw_data(df: pd.DataFrame, validation: dict[str, Any]) -> pd.DataFrame:
    """Check schema, missing values and value ranges of the raw hourly data.

    All problems are collected and reported together in one clear error, so a broken
    file can be fixed in one go. Returns the input unchanged when it is valid.

    Args:
        df: Raw hourly data (hour.csv).
        validation: ``required_columns`` (list) and ``ranges``
            (``{column: {"min": x, "max": y}}``, both bounds inclusive).

    Raises:
        DataValidationError: if any check fails.
    """
    errors: list[str] = []

    required = list(validation["required_columns"])
    missing = [c for c in required if c not in df.columns]
    if missing:
        errors.append(f"missing required columns: {missing}")

    present = [c for c in required if c in df.columns]
    null_counts = df[present].isna().sum()
    for col, n in null_counts[null_counts > 0].items():
        errors.append(f"column '{col}' has {n} missing value(s)")

    for col, bounds in validation.get("ranges", {}).items():
        if col not in df.columns:
            continue
        values = pd.to_numeric(df[col], errors="coerce")
        non_numeric = values.isna() & df[col].notna()
        if non_numeric.any():
            errors.append(
                f"column '{col}' has {int(non_numeric.sum())} non-numeric value(s), "
                f"e.g. {df.loc[non_numeric, col].iloc[0]!r}"
            )
        lo, hi = bounds.get("min"), bounds.get("max")
        out_of_range = pd.Series(False, index=df.index)
        if lo is not None:
            out_of_range |= values < lo
        if hi is not None:
            out_of_range |= values > hi
        if out_of_range.any():
            bad = values[out_of_range]
            errors.append(
                f"column '{col}' has {len(bad)} value(s) outside [{lo}, {hi}] "
                f"(observed min={bad.min()}, max={bad.max()}, "
                f"first bad row index={bad.index[0]})"
            )

    if "dteday" in df.columns:
        dates = pd.to_datetime(df["dteday"], format=DATE_FORMAT, errors="coerce")
        n_bad = int((dates.isna() & df["dteday"].notna()).sum())
        if n_bad:
            errors.append(
                f"column 'dteday' has {n_bad} value(s) that are not valid "
                f"{DATE_FORMAT} dates"
            )

    if errors:
        message = "Raw data validation failed:\n  - " + "\n  - ".join(errors)
        raise DataValidationError(message)

    logger.info("Raw data validation passed: %d rows, %d columns", len(df), df.shape[1])
    return df


def preprocess_hours(df: pd.DataFrame, leakage_columns: list[str]) -> pd.DataFrame:
    """Drop leakage / id columns and parse the date.

    ``casual`` and ``registered`` add up exactly to the target ``cnt``, so keeping them
    would leak the answer into the features. ``instant`` is just a row id.
    """
    out = df.drop(columns=[c for c in leakage_columns if c in df.columns])
    out["dteday"] = pd.to_datetime(out["dteday"], format=DATE_FORMAT)
    out = out.sort_values(["dteday", "hr"]).reset_index(drop=True)
    return out


def split_by_year(
    df: pd.DataFrame, train_year: int, production_year: int
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split into training data (e.g. 2011) and "production" data (e.g. 2012)."""
    year = df["dteday"].dt.year
    train = df[year == train_year].reset_index(drop=True)
    production = df[year == production_year].reset_index(drop=True)
    if train.empty:
        raise DataValidationError(f"no rows found for train_year={train_year}")
    if production.empty:
        raise DataValidationError(
            f"no rows found for production_year={production_year}"
        )
    logger.info(
        "Split: %d training rows (%d), %d production rows (%d)",
        len(train),
        train_year,
        len(production),
        production_year,
    )
    return train, production
