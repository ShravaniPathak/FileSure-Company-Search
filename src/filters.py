
import pandas as pd


def get_filter_options(df):
    """
    Return unique states and statuses for the UI.
    """

    states = sorted(
        df["state"]
        .dropna()
        .astype(str)
        .str.strip()
        .loc[lambda values: values != ""]
        .unique()
        .tolist()
    )

    statuses = sorted(
        df["status"]
        .dropna()
        .astype(str)
        .str.strip()
        .loc[lambda values: values != ""]
        .unique()
        .tolist()
    )

    return {
        "states": ["All States"] + states,
        "statuses": ["All Statuses"] + statuses
    }


def apply_filters(
    df,
    selected_state="All States",
    selected_status="All Statuses"
):
    """
    Filter companies by state and status.

    Filters are applied as hard constraints.
    They do not increase search confidence.
    """

    filtered_df = df.copy()

    if selected_state and selected_state != "All States":
        filtered_df = filtered_df[
            filtered_df["state"].str.casefold()
            == selected_state.strip().casefold()
        ]

    if selected_status and selected_status != "All Statuses":
        filtered_df = filtered_df[
            filtered_df["status"].str.casefold()
            == selected_status.strip().casefold()
        ]

    return filtered_df.reset_index(drop=True)
