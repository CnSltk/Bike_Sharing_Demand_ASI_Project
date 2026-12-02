"""data_processing: raw hour.csv -> validated, leakage-free 2011/2012 splits."""

from .pipeline import create_pipeline

__all__ = ["create_pipeline"]
