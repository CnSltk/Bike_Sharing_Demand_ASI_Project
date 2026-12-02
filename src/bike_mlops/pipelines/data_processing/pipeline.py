"""data_processing pipeline definition."""

from kedro.pipeline import Node, Pipeline

from .nodes import preprocess_hours, split_by_year, validate_raw_data


def create_pipeline(**kwargs) -> Pipeline:
    return Pipeline(
        [
            Node(
                func=validate_raw_data,
                inputs=["hour_raw", "params:data_processing.validation"],
                outputs="hour_validated",
                name="validate_raw_data_node",
            ),
            Node(
                func=preprocess_hours,
                inputs=["hour_validated", "params:data_processing.leakage_columns"],
                outputs="hour_preprocessed",
                name="preprocess_hours_node",
            ),
            Node(
                func=split_by_year,
                inputs=[
                    "hour_preprocessed",
                    "params:data_processing.train_year",
                    "params:data_processing.production_year",
                ],
                outputs=["train_2011", "production_2012"],
                name="split_by_year_node",
            ),
        ]
    )
