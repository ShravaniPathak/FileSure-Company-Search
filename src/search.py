
import pandas as pd
from rapidfuzz import fuzz

from src.preprocessing import (
    normalize_text,
    normalize_company_number
)

from src.confidence import (
    calculate_confidence,
    get_match_description
)


STRONG_FUZZY_THRESHOLD = 88
MODERATE_FUZZY_THRESHOLD = 78
WEAK_FUZZY_THRESHOLD = 68

RESULT_COLUMNS = [
    "company_number",
    "name",
    "old_name",
    "state",
    "incorporated",
    "status",
    "paid_up_capital_inr",
    "match_type",
    "similarity",
    "confidence",
    "confidence_label",
    "match_reason",
    "matched_field",
]


def is_company_number_query(query):
    """
    Identify inputs that look like company registration numbers.

    This prevents an incorrect registration number from
    accidentally matching unrelated company names.
    """

    compact = normalize_company_number(query)

    return (
        len(compact) >= 12
        and any(char.isalpha() for char in compact)
        and any(char.isdigit() for char in compact)
    )


def classify_name_match(query, candidate, field):
    """
    Classify a query against a current or previous company name.
    """

    if not candidate:
        return None

    normalized_query = normalize_text(query)
    normalized_candidate = normalize_text(candidate)

    if not normalized_query or not normalized_candidate:
        return None

    # 1. Exact match.
    if query.strip().casefold() == candidate.strip().casefold():
        match_type = (
            "exact_current_name"
            if field == "current"
            else "exact_previous_name"
        )

        return match_type, 100, field

    # 2. Normalized exact match.
    if normalized_query == normalized_candidate:
        match_type = (
            "normalized_current_name"
            if field == "current"
            else "normalized_previous_name"
        )

        return match_type, 100, field

    # 3. Prefix match.
    if (
        len(normalized_query) >= 3
        and normalized_candidate.startswith(normalized_query)
    ):
        return "prefix_match", 100, field

    # 4. Avoid broad fuzzy matching on very short queries.
    if len(normalized_query) < 4:
        return None

    # 5. Calculate conservative similarity scores.
    ratio = fuzz.ratio(
        normalized_query,
        normalized_candidate
    )

    token_sort_ratio = fuzz.token_sort_ratio(
        normalized_query,
        normalized_candidate
    )

    similarity = max(ratio, token_sort_ratio)

    if similarity >= STRONG_FUZZY_THRESHOLD:

        match_type = (
            "strong_fuzzy_current_name"
            if field == "current"
            else "strong_fuzzy_previous_name"
        )

        return match_type, similarity, field

    if similarity >= MODERATE_FUZZY_THRESHOLD:
        return "moderate_fuzzy_match", similarity, field

    if similarity >= WEAK_FUZZY_THRESHOLD:
        return "weak_fuzzy_match", similarity, field

    return None


def get_best_company_match(query, row):
    """
    Find the strongest match for an individual company.
    """

    matches = []

    current_match = classify_name_match(
        query,
        row["name"],
        "current"
    )

    if current_match:
        match_type, similarity, field = current_match

        matches.append({
            "match_type": match_type,
            "similarity": similarity,
            "matched_field": field
        })

    previous_match = classify_name_match(
        query,
        row["old_name"],
        "previous"
    )

    if previous_match:
        match_type, similarity, field = previous_match

        matches.append({
            "match_type": match_type,
            "similarity": similarity,
            "matched_field": field
        })

    if not matches:
        return None

    priority = {
        "exact_current_name": 10,
        "exact_previous_name": 9,
        "normalized_current_name": 8,
        "normalized_previous_name": 7,
        "prefix_match": 6,
        "strong_fuzzy_current_name": 5,
        "strong_fuzzy_previous_name": 4,
        "moderate_fuzzy_match": 3,
        "weak_fuzzy_match": 2,
    }

    return max(
        matches,
        key=lambda item: (
            priority.get(item["match_type"], 0),
            item["similarity"]
        )
    )


def build_results(df, matches, ambiguous=False):
    """
    Convert matched records into a ranked result DataFrame.
    """

    if not matches:
        return pd.DataFrame(columns=RESULT_COLUMNS)

    results_df = pd.DataFrame(matches)

    confidence_values = []
    confidence_labels = []
    match_reasons = []

    for _, row in results_df.iterrows():

        confidence = calculate_confidence(
            match_type=row["match_type"],
            similarity=row["similarity"],
            ambiguous=ambiguous
        )

        confidence_values.append(confidence["confidence"])
        confidence_labels.append(confidence["confidence_label"])

        match_reasons.append(
            get_match_description(row["match_type"])
        )

    results_df["confidence"] = confidence_values
    results_df["confidence_label"] = confidence_labels
    results_df["match_reason"] = match_reasons

    results_df = results_df.drop_duplicates(
        subset=["company_number"],
        keep="first"
    )

    results_df = results_df.sort_values(
        by=["confidence", "similarity"],
        ascending=[False, False]
    )

    return results_df.reset_index(drop=True)


def search_companies(df, query):
    """
    Search companies using a tiered matching strategy.

    Priority:
        1. Exact company number
        2. Exact current name
        3. Exact previous name
        4. Normalized name
        5. Prefix match
        6. Fuzzy name match
    """

    query = str(query).strip()

    if not query:
        return pd.DataFrame(columns=RESULT_COLUMNS)

    normalized_query = normalize_text(query)
    normalized_number = normalize_company_number(query)

    if not normalized_query and not normalized_number:
        return pd.DataFrame(columns=RESULT_COLUMNS)

    # --------------------------------------------------
    # PRIORITY 1: EXACT COMPANY NUMBER
    # --------------------------------------------------

    number_matches = df[
        df["normalized_company_number"] == normalized_number
    ]

    if not number_matches.empty:

        matches = []

        for _, row in number_matches.iterrows():

            matches.append({
                **row.to_dict(),
                "match_type": "exact_company_number",
                "similarity": 100,
                "matched_field": "company_number"
            })

        return build_results(df, matches)

    # If the query looks like a registration number,
    # do not search company names or perform fuzzy matching.
    if is_company_number_query(query):
        return pd.DataFrame(columns=RESULT_COLUMNS)

    # --------------------------------------------------
    # PRIORITY 2-3: EXACT CURRENT/PREVIOUS NAME
    # --------------------------------------------------

    exact_matches = []

    for _, row in df.iterrows():

        for field, column in [
            ("current", "name"),
            ("previous", "old_name")
        ]:

            candidate = str(row[column] or "").strip()

            if candidate.casefold() == query.casefold():

                match_type = (
                    "exact_current_name"
                    if field == "current"
                    else "exact_previous_name"
                )

                exact_matches.append({
                    **row.to_dict(),
                    "match_type": match_type,
                    "similarity": 100,
                    "matched_field": field
                })

    if exact_matches:
        return build_results(
            df,
            exact_matches,
            ambiguous=len(exact_matches) > 1
        )

    # --------------------------------------------------
    # PRIORITY 4: NORMALIZED EXACT NAME
    # --------------------------------------------------

    normalized_matches = []

    for _, row in df.iterrows():

        for field, column in [
            ("current", "normalized_name"),
            ("previous", "normalized_old_name")
        ]:

            candidate = str(row[column] or "")

            if candidate and candidate == normalized_query:

                match_type = (
                    "normalized_current_name"
                    if field == "current"
                    else "normalized_previous_name"
                )

                normalized_matches.append({
                    **row.to_dict(),
                    "match_type": match_type,
                    "similarity": 100,
                    "matched_field": field
                })

    if normalized_matches:
        return build_results(
            df,
            normalized_matches,
            ambiguous=len(normalized_matches) > 1
        )

    # --------------------------------------------------
    # PRIORITY 5: PREFIX MATCH
    # --------------------------------------------------

    prefix_matches = []

    for _, row in df.iterrows():

        for field, column in [
            ("current", "normalized_name"),
            ("previous", "normalized_old_name")
        ]:

            candidate = str(row[column] or "")

            if (
                len(normalized_query) >= 3
                and candidate.startswith(normalized_query)
            ):

                prefix_matches.append({
                    **row.to_dict(),
                    "match_type": "prefix_match",
                    "similarity": 100,
                    "matched_field": field
                })

                break

    if prefix_matches:
        return build_results(df, prefix_matches)

    # --------------------------------------------------
    # PRIORITY 6: FUZZY NAME MATCHING
    # --------------------------------------------------

    fuzzy_matches = []

    for _, row in df.iterrows():

        match = get_best_company_match(query, row)

        if match is not None:

            fuzzy_matches.append({
                **row.to_dict(),
                **match
            })

    if not fuzzy_matches:
        return pd.DataFrame(columns=RESULT_COLUMNS)

    return build_results(df, fuzzy_matches)
