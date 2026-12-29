from pathlib import Path

import pandas as pd

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "companies.csv"

REQUIRED_COLUMNS = [
    "company_number",
    "name",
    "old_name",
    "state",
    "incorporated",
    "status",
    "paid_up_capital_inr",
]

def load_companies(file_path=DATA_PATH):
    """
    Load company records from a CSV file.

    Returns:
        pandas.DataFrame: Cleaned company dataset.
    """

    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(
            f"Dataset not found at: {file_path}. "
            "Place companies.csv inside the data directory."
        )

    try:
        df = pd.read_csv(file_path, dtype=str)
    except pd.errors.EmptyDataError:
        raise ValueError("The CSV file is empty.")

    # Standardize column names.
    df.columns = df.columns.str.strip().str.lower()

    missing_columns = [
        column for column in REQUIRED_COLUMNS
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {', '.join(missing_columns)}"
        )

    # Remove completely empty rows.
    df = df.dropna(how="all").copy()

    # Standardize text fields while preserving original names.
    text_columns = [
        "company_number",
        "name",
        "old_name",
        "state",
        "status",
    ]

    for column in text_columns:
        df[column] = df[column].fillna("").str.strip()

    # Convert date and numeric fields.
    df["incorporated"] = pd.to_datetime(
        df["incorporated"],
        errors="coerce"
    )

    df["paid_up_capital_inr"] = pd.to_numeric(
        df["paid_up_capital_inr"],
        errors="coerce"
    )

    # A company number is the unique identifier.
    df = df[df["company_number"] != ""].copy()

    # Remove duplicate records by company number.
    df = df.drop_duplicates(
        subset=["company_number"],
        keep="first"
    )

    return df.reset_index(drop=True)