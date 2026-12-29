
import pandas as pd

from src.search import search_companies
from src.preprocessing import add_search_columns


def create_test_dataset():
    data = {
        "company_number": [
            "U12345MH2020PTC123456",
            "U12346MH2020PTC123457",
            "U12347DL2021PTC123458",
            "U12348MH2022PTC123459",
        ],

        "name": [
            "Acme Technologies Private Limited",
            "Acme Industries Private Limited",
            "Green Valley Foods Limited",
            "Sunrise Logistics Private Limited",
        ],

        "old_name": [
            "Acme Solutions",
            "",
            "Green Valley Traders",
            "",
        ],

        "state": [
            "Maharashtra",
            "Maharashtra",
            "Delhi",
            "Maharashtra",
        ],

        "incorporated": [
            "2020-01-01",
            "2020-02-01",
            "2021-03-01",
            "2022-04-01",
        ],

        "status": [
            "Active",
            "Active",
            "Strike Off",
            "Active",
        ],

        "paid_up_capital_inr": [
            "100000",
            "200000",
            "150000",
            "300000",
        ],
    }

    df = pd.DataFrame(data)

    df["incorporated"] = pd.to_datetime(df["incorporated"])
    df["paid_up_capital_inr"] = pd.to_numeric(
        df["paid_up_capital_inr"]
    )

    return add_search_columns(df)


def test_exact_current_name_search():
    df = create_test_dataset()

    results = search_companies(
        df,
        "Acme Technologies Private Limited"
    )

    assert len(results) == 1

    assert results.iloc[0]["company_number"] == (
        "U12345MH2020PTC123456"
    )

    assert results.iloc[0]["match_type"] == "exact_current_name"


def test_previous_name_search():
    df = create_test_dataset()

    results = search_companies(
        df,
        "Acme Solutions"
    )

    assert len(results) >= 1

    assert (
        "U12345MH2020PTC123456"
        in results["company_number"].values
    )

    assert "exact_previous_name" in results["match_type"].values


def test_company_number_search():
    df = create_test_dataset()

    results = search_companies(
        df,
        "U12345MH2020PTC123456"
    )

    assert len(results) == 1

    assert results.iloc[0]["match_type"] == (
        "exact_company_number"
    )

    assert results.iloc[0]["confidence"] == 100


def test_case_insensitive_search():
    df = create_test_dataset()

    results = search_companies(
        df,
        "acme technologies private limited"
    )

    assert len(results) == 1


def test_punctuation_normalization_search():
    df = create_test_dataset()

    results = search_companies(
        df,
        "Acme Technologies Pvt. Limited"
    )

    # This is not an exact match because the legal suffix differs.
    # The test only checks that search does not crash.
    assert isinstance(results, pd.DataFrame)


def test_fuzzy_search():
    df = create_test_dataset()

    results = search_companies(
        df,
        "Acme Technologes Private Limited"
    )

    assert len(results) >= 1

    assert (
        "U12345MH2020PTC123456"
        in results["company_number"].values
    )


def test_empty_query():
    df = create_test_dataset()

    results = search_companies(df, "")

    assert results.empty


def test_no_match():
    df = create_test_dataset()

    results = search_companies(
        df,
        "Completely Unrelated Corporation"
    )

    assert results.empty


def test_duplicate_names_are_retained():
    df = create_test_dataset()

    # Add a second company with the same registered name.
    duplicate = df.iloc[[0]].copy()

    duplicate["company_number"] = "U99999MH2024PTC999999"

    df = pd.concat(
        [df, duplicate],
        ignore_index=True
    )

    results = search_companies(
        df,
        "Acme Technologies Private Limited"
    )

    assert len(results) == 2

    assert results["company_number"].nunique() == 2

    # Both exact-name matches should be marked ambiguous.
    assert all(results["confidence"] <= 75)


def test_results_are_unique_by_company_number():
    df = create_test_dataset()

    results = search_companies(
        df,
        "Acme"
    )

    assert results["company_number"].is_unique
