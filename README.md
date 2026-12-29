# Company Search Application 

https://filesure-company-search.streamlit.app/

A Python-based company search application built using **Streamlit, Pandas, and RapidFuzz**. It allows users to find companies using their current name, previous name, or company registration number, even when the search query contains spelling mistakes or formatting differences.

The application works directly with a CSV dataset and performs all data processing and searching in memory. No database is required.

## Features

- **Flexible company search:** Search using a company's current name, previous name, or registration number.
- **Fuzzy matching:** Find companies even when the search query contains spelling mistakes, missing characters, or minor variations.
- **Text normalization:** Handle differences in capitalization, punctuation, and whitespace.
- **Match confidence:** Display a confidence score and label for every result.
- **Match explanations:** Explain why a particular company appeared in the search results.
- **State filtering:** Filter companies by their registered state.
- **Status filtering:** Filter companies by their current status.
- **Duplicate-name handling:** Display multiple companies with the same name rather than treating them as a single company.
- **No-results handling:** Provide helpful suggestions when no matching companies are found.
- **Responsive interface:** Clean, intuitive interface designed for both desktop and mobile screens.
- **CSV-based storage:** Load and process company records using Pandas without requiring a database.

## Tech Stack

| Technology | Purpose |
|---|---|
| Python | Core application logic |
| Streamlit | Web application and user interface |
| Pandas | CSV loading, data processing, and filtering |
| RapidFuzz | Fuzzy string matching and similarity calculations |
| Pytest | Automated testing |

## Project Structure

```text
company-search/
│
├── app.py
├── requirements.txt
├── README.md
│
├── data/
│   └── companies.csv
│
├── src/
│   ├── __init__.py
│   ├── data_loader.py
│   ├── preprocessing.py
│   ├── search.py
│   ├── confidence.py
│   └── filters.py
│
├── tests/
│   ├── __init__.py
│   ├── test_preprocessing.py
│   ├── test_search.py
│   └── test_confidence.py
│
└── .streamlit/
    └── config.toml
```

### Module Responsibilities

- `app.py`: Main Streamlit application, user interface, search form, and result display.
- `data_loader.py`: Loads the CSV dataset, validates required columns, and converts data into appropriate types.
- `preprocessing.py`: Normalizes company names and registration numbers and creates searchable columns.
- `search.py`: Implements exact matching, fuzzy matching, match classification, and result ranking.
- `confidence.py`: Calculates match confidence scores, assigns confidence labels, and generates match explanations.
- `filters.py`: Provides state and status filter options and applies the selected filters.
- `tests/`: Contains automated tests for preprocessing, search, and confidence calculation.

## Installation and Setup

### 1. Clone the Repository

```bash
git clone <repository-url>
cd company-search
```

Replace `<repository-url>` with the actual Git repository URL.

### 2. Create a Virtual Environment

Creating a virtual environment keeps the project's dependencies isolated.

**Windows:**

```bash
python -m venv venv
venv\Scripts\activate
```

**Linux / macOS:**

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

Install the required packages using:

```bash
pip install -r requirements.txt
```

The `requirements.txt` file contains:

```text
streamlit>=1.40.0
pandas>=2.2.0
rapidfuzz>=3.10.0
pytest>=8.0.0
```

### 4. Add the Dataset

Place the company dataset inside the `data/` directory.

```text
data/
└── companies.csv
```

The CSV file must contain the following columns:

| Column | Description |
|---|---|
| `company_number` | Unique company registration number |
| `name` | Current company name |
| `old_name` | Previous company name, if available |
| `state` | State in which the company is registered |
| `incorporated` | Company incorporation date |
| `status` | Current company status |
| `paid_up_capital_inr` | Paid-up capital in INR |

The application validates the required columns when loading the dataset.

### 5. Run the Application

Start the Streamlit application using:

```bash
streamlit run app.py
```

Streamlit will start a local development server. Open the URL displayed in your terminal, usually:

```text
http://localhost:8501
```

You can now search for companies using their names or registration numbers and apply state and status filters.

## Matching and Search Logic

The search engine combines exact matching, text normalization, prefix matching, token-based similarity, and fuzzy string matching to retrieve relevant company records.

The matching process is designed to handle both exact queries and imperfect user input while distinguishing between different types of matches.

### 1. Data Loading and Preprocessing

When the application starts, the CSV dataset is loaded into a Pandas DataFrame.

The preprocessing module creates additional normalized columns for searching while preserving the original company information for display.

Two types of normalization are performed.

**Company Name Normalization**

The `normalize_text()` function:

1. Converts text into a consistent Unicode representation.
2. Removes accent and diacritic marks.
3. Converts text to lowercase using `casefold()`.
4. Replaces punctuation with spaces.
5. Removes extra whitespace.

For example:

```text
Original:    "  ACME Technologies Pvt. Ltd. "
Normalized:  "acme technologies pvt ltd"
```

This allows the search engine to recognize equivalent text despite differences in capitalization, punctuation, or spacing.

Legal suffixes such as `Private Limited`, `Limited`, and `LLP` are retained during normalization so that potentially meaningful differences between company names are not discarded.

**Company Registration Number Normalization**

The `normalize_company_number()` function:

- Converts registration numbers to uppercase.
- Removes whitespace, hyphens, and forward slashes.

For example:

```text
Original:    "u12345 mh 2020 ptc 123456"
Normalized:  "U12345MH2020PTC123456"
```

The normalized values are stored in additional DataFrame columns:

- `normalized_name`
- `normalized_old_name`
- `normalized_company_number`

The original columns remain unchanged.

### 2. Search Across Multiple Fields

For every company record, the search engine checks three fields:

1. Current company name (`name`)
2. Previous company name (`old_name`)
3. Company registration number (`company_number`)

Each field is evaluated independently.

If multiple fields match the query, the system selects the strongest match for that company using a predefined match-priority order.

This ensures that an exact registration number match takes precedence over a fuzzy company-name match.

### 3. Exact Matching

Exact matching is performed before fuzzy matching.

The search engine supports:

| Match Type | Description | Base Score |
|---|---|---:|
| Exact company number | Registration number matches exactly | 100 |
| Exact current name | Current company name matches exactly | 98 |
| Exact previous name | Previous company name matches exactly | 96 |
| Normalized current name | Current name matches after normalization | 95 |
| Normalized previous name | Previous name matches after normalization | 93 |

For example, searching for:

```text
ACME Technologies Private Limited
```

can find the corresponding company even if the stored name uses different capitalization or punctuation.

An exact previous-name match also allows users to find a company using an older registered name.

### 4. Prefix Matching

Prefix matching identifies company names that begin with the search query.

For example:

```text
Search query: Green Valley

Possible match: Green Valley Foods Limited
```

The implementation uses the normalized company names and checks whether the candidate name starts with the normalized query.

Prefix matching is useful when users remember only the beginning of a company name.

It is assigned a base score of 85.

### 5. Fuzzy String Matching

Fuzzy matching helps identify companies when the user enters a misspelled or incomplete name.

The application uses the **RapidFuzz** library and evaluates name similarity using three algorithms.

**a. Ratio Matching**

`fuzz.ratio()` calculates the overall similarity between two strings.

It is useful for identifying spelling variations and minor character differences.

Example:

```text
Query:     Acme Technologis
Candidate: Acme Technologies
```

**b. Partial Ratio Matching**

`fuzz.partial_ratio()` compares the shorter string against parts of the longer string.

It helps identify a company when the user enters only part of its name.

**c. Token Set Ratio Matching**

`fuzz.token_set_ratio()` compares the unique words in two strings.

It helps identify similar names even when the word order differs.

For example:

```text
Query:     Green Valley Foods
Candidate: Foods Green Valley Limited
```

The search engine calculates all three similarity scores and uses the highest score:

```python
similarity = max(
    fuzz.ratio(normalized_query, normalized_candidate),
    fuzz.partial_ratio(normalized_query, normalized_candidate),
    fuzz.token_set_ratio(normalized_query, normalized_candidate)
)
```

The resulting similarity score is used to classify the match.

**Fuzzy Matching Thresholds**

| Match Type | Similarity Threshold | Description |
|---|---:|---|
| Strong fuzzy match | 90 or above | Very similar company name |
| Strong token match | Token score of 82 or above | Strong word-level similarity |
| Moderate fuzzy match | 75–89 | Partially similar company name |
| Weak fuzzy match | 55–74 | Some similarity, but potentially incorrect |

The thresholds are used to decide which matches should be returned and how they should be classified.

### 6. Fuzzy Company Number Matching

Registration numbers are also checked for similarity.

The matching process:

1. Normalizes the query and candidate registration numbers.
2. Checks for an exact match first.
3. Only considers fuzzy matching when the normalized query contains at least 12 characters.
4. Uses `fuzz.ratio()` to calculate similarity.
5. Accepts a fuzzy registration number match when the similarity is at least 90.

An exact registration number match receives a score of 100.

A fuzzy registration number match is capped at 85 to distinguish it from an exact registration number match.

Fuzzy registration number results should be treated as possible matches rather than confirmed company identities.

### 7. Match Prioritization

A company may match the search query through more than one field.

For example, a query might match both a company's current name and its previous name.

To avoid displaying multiple results for the same company, the search engine selects its strongest match according to the following priority:

| Priority | Match Type |
|---:|---|
| 1 | Exact company number |
| 2 | Exact current name |
| 3 | Exact previous name |
| 4 | Normalized current name |
| 5 | Normalized previous name |
| 6 | Strong fuzzy current name |
| 7 | Strong fuzzy previous name |
| 8 | Prefix match |
| 9 | Strong token match |
| 10 | Moderate fuzzy match |
| 11 | Weak fuzzy match |
| 12 | Fuzzy company number |

If two matches have the same priority, their similarity scores are used as a secondary ranking criterion.

Each company number appears only once in the final search results.

### 8. Confidence Score Calculation

The application assigns every result a confidence score between 0 and 100.

The score is based on the match type and, for fuzzy matches, the calculated similarity.

The base scores are:

| Match Type | Base Confidence |
|---|---:|
| Exact company number | 100 |
| Exact current name | 98 |
| Exact previous name | 96 |
| Normalized current name | 95 |
| Normalized previous name | 93 |
| Strong fuzzy current name | 92 |
| Strong fuzzy previous name | 88 |
| Prefix match | 85 |
| Strong token match | 82 |
| Moderate fuzzy match | 75 |
| Weak fuzzy match | 55 |

For fuzzy name matches and strong token matches, the confidence score is limited by the actual similarity score.

For example:

```text
Match type: Strong fuzzy current name
Similarity: 91

Confidence score: 91
```

For fuzzy registration number matches, the confidence score is calculated separately and capped at 85.

**Ambiguity Handling**

When an exact or normalized name matches multiple company records, the search engine reduces the confidence score to a maximum of 75.

This prevents multiple companies with identical names from being presented as equally certain unique identities.

For example, if three companies share the same current name, all matching records can be displayed, but their confidence scores are capped.

**Confidence Labels**

The numerical confidence score is converted into a readable label:

| Confidence Score | Label |
|---|---|
| 95–100 | Very High |
| 85–94 | High |
| 70–84 | Possible |
| 50–69 | Low |
| Below 50 | Weak |

These scores are heuristic indicators of matching strength, not statistically calibrated probabilities that a result is the correct legal entity.

### 9. Match Explanations

Each search result includes a short explanation describing why it matched.

Examples include:

- Exact company registration number match
- Exact current company name match
- Exact previous company name match
- Company name matched after text normalization
- Very similar spelling found in the current company name
- Previous company name matched after text normalization
- Registration number is similar, but not an exact match

This makes the search process more transparent and helps users understand why a result appeared.

### 10. Filtering and Result Display

State and status filters are applied to the search results after the matching process.

The filtering module supports:

- Filtering by a selected state.
- Filtering by a selected company status.
- Viewing all states or statuses when the default option is selected.

The application distinguishes between two situations:

- **No search matches:** No companies matched the entered query.
- **No results after filtering:** Search matches were found, but the selected state or status filters excluded them.

This distinction provides clearer feedback instead of incorrectly suggesting that the company does not exist.

## Running Tests

The project uses **Pytest** for automated testing.

Tests cover:

- Text normalization and punctuation handling.
- Company registration number normalization.
- Exact current-name matching.
- Previous-name matching.
- Exact registration number matching.
- Case-insensitive search.
- Fuzzy search for spelling mistakes.
- Empty-query handling.
- No-match scenarios.
- Duplicate company-name handling.
- Confidence score calculation.
- Confidence labels and match explanations.

### Run All Tests

From the project root directory, execute:

```bash
python -m pytest tests/ -v
```

### Run Individual Test Files

Test preprocessing:

```bash
python -m pytest tests/test_preprocessing.py -v
```

Test search functionality:

```bash
python -m pytest tests/test_search.py -v
```

Test confidence calculation:

```bash
python -m pytest tests/test_confidence.py -v
```

A successful test run displays the individual test results and a summary of passed and failed tests.

## Design Decisions

- **No database:** The CSV file is the source of truth, and Pandas handles data processing in memory.
- **Modular architecture:** Search, preprocessing, confidence calculation, filtering, and UI logic are separated into independent modules.
- **Explainable matching:** Every result includes a match type, confidence score, and explanation.
- **Multiple matching strategies:** Exact matching and fuzzy matching work together to support both precise and imperfect queries.
- **Duplicate preservation:** Companies sharing the same name are retained as separate records and distinguished using their registration numbers and other available details.

## Future Improvements

Potential enhancements include:

- Improving ambiguity detection using the score difference between competing results.
- Introducing more advanced company-name comparison and legal-suffix conflict handling.
- Adding pagination for large result sets.
- Improving typo detection for company registration numbers.
- Adding sorting options based on incorporation date, capital, and company status.
- Optimizing search performance for significantly larger datasets.
- Adding more comprehensive test cases for edge cases and conflicting matches.

---

**Note:** The confidence scores are rule-based estimates intended to help users interpret search results. They should not be treated as verified identity scores or legal confirmation of a company's registration details.
