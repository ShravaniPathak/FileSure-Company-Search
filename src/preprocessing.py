import re
import unicodedata

def normalize_text(value):
    """
    Normalize text for comparison.

    Examples:
        "ABC  Pvt. Ltd." -> "abc pvt ltd"
        "  Green-Tech  " -> "green tech"
    """

    if value is None:
        return ""

    value = str(value)

    # Normalize Unicode characters.
    value = unicodedata.normalize("NFKD", value)

    # Remove accents and convert to lowercase.
    value = "".join(
        char for char in value
        if not unicodedata.combining(char)
    )

    value = value.casefold()

    # Replace punctuation with spaces.
    value = re.sub(r"[^\w\s]", " ", value)

    # Collapse repeated whitespace.
    value = re.sub(r"\s+", " ", value)

    return value.strip()

def normalize_company_number(value):
    """
    Normalize company numbers for exact comparison.

    Removes spaces and common separators, but does not
    perform fuzzy matching or change the identifier itself.
    """

    if value is None:
        return ""

    value = str(value).strip().upper()

    return re.sub(r"[\s/-]+", "", value)

def add_search_columns(df):
    """
    Add normalized columns used by the search engine.
    Original dataset columns remain unchanged.
    """

    df = df.copy()

    df["normalized_name"] = df["name"].apply(normalize_text)

    df["normalized_old_name"] = df["old_name"].apply(
        normalize_text
    )

    df["normalized_company_number"] = (
        df["company_number"].apply(normalize_company_number)
    )

    return df