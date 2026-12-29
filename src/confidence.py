
MATCH_SCORES = {
    "exact_company_number": 100,
    "exact_current_name": 98,
    "exact_previous_name": 96,
    "normalized_current_name": 95,
    "normalized_previous_name": 93,
    "strong_fuzzy_current_name": 92,
    "strong_fuzzy_previous_name": 88,
    "prefix_match": 85,
    "strong_token_match": 82,
    "moderate_fuzzy_match": 75,
    "weak_fuzzy_match": 55,
}

def get_confidence_label(score):
    """Convert a numeric score into a readable label."""

    if score >= 95:
        return "Very High"
    elif score >= 85:
        return "High"
    elif score >= 70:
        return "Possible"
    elif score >= 50:
        return "Low"
    else:
        return "Weak"


def calculate_confidence(
    match_type,
    similarity=100,
    ambiguous=False,
    competing_results=False
):
    """
    Calculate a heuristic confidence score.

    Exact company-number matches are 100 only when unique.
    Name matches can be reduced due to ambiguity.
    """

    base_score = MATCH_SCORES.get(match_type, 40)

    # Fuzzy matching should account for actual text similarity.
    if "fuzzy" in match_type or match_type == "strong_token_match":
        score = min(base_score, round(similarity))
    else:
        score = base_score

    # Multiple companies sharing a matching name creates ambiguity.
    if ambiguous:
        score = min(score, 75)

    # A competing result makes identification less certain.
    if competing_results:
        score = min(score, 85)

    score = max(0, min(100, score))

    return {
        "confidence": score,
        "confidence_label": get_confidence_label(score)
    }


def get_match_description(match_type):
    """Explain why a company appeared in the results."""

    descriptions = {
        "exact_company_number":
            "Exact company registration number match",

        "exact_current_name":
            "Exact current company name match",

        "exact_previous_name":
            "Exact previous company name match",

        "normalized_current_name":
            "Company name matched after text normalization",

        "normalized_previous_name":
            "Previous company name matched after text normalization",

        "strong_fuzzy_current_name":
            "Very similar spelling found in the current company name",

        "strong_fuzzy_previous_name":
            "Very similar spelling found in a previous company name",

        "prefix_match":
            "Company name begins with your search query",

        "strong_token_match":
            "Company name contains matching words",

        "moderate_fuzzy_match":
            "Partially similar company name found",

        "weak_fuzzy_match":
            "Some similarity found, but the match may be incorrect",

        "fuzzy_company_number":
            "Registration number is similar, but not an exact match",
    }

    return descriptions.get(
        match_type,
        "Possible company match"
    )
