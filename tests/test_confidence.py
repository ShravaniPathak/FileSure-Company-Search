
from src.confidence import (
    calculate_confidence,
    get_confidence_label,
    get_match_description
)


def test_exact_company_number_score():
    result = calculate_confidence("exact_company_number")

    assert result["confidence"] == 100
    assert result["confidence_label"] == "Very High"


def test_exact_current_name_score():
    result = calculate_confidence("exact_current_name")

    assert result["confidence"] == 98


def test_exact_previous_name_score():
    result = calculate_confidence("exact_previous_name")

    assert result["confidence"] == 96


def test_ambiguous_name_reduces_confidence():
    result = calculate_confidence(
        "exact_current_name",
        ambiguous=True
    )

    assert result["confidence"] == 75
    assert result["confidence_label"] == "Possible"


def test_competing_results_reduce_confidence():
    result = calculate_confidence(
        "exact_current_name",
        competing_results=True
    )

    assert result["confidence"] == 85


def test_fuzzy_score_uses_similarity():
    result = calculate_confidence(
        "strong_fuzzy_current_name",
        similarity=91
    )

    assert result["confidence"] == 91


def test_confidence_labels():
    assert get_confidence_label(98) == "Very High"
    assert get_confidence_label(90) == "High"
    assert get_confidence_label(75) == "Possible"
    assert get_confidence_label(55) == "Low"
    assert get_confidence_label(30) == "Weak"


def test_match_description():
    description = get_match_description("exact_current_name")

    assert "Exact current company name match" == description
