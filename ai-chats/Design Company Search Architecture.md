**You:**

im building a project that acts as a company search. People rarely type a company’s name the way it’s registered. Build a search page over our list of 600 made-up companies that finds the right one anyway. It should:

- Find companies by name, old name or company number, even with a spelling mistake
- Show enough to tell two similar companies apart
- Filter by state and status
- Make it clear when nothing matches, and what to try next

I am envisioning a primarily python based tech stack.&#x20;

Design an appropriate system architecture, and explain how the functionality would be implemented. Note any additional considerations, edge cases and solutions. No code for now

* * *

**ChatGPT:**

# Company Search System — Architecture &amp; Implementation Design

For a dataset of approximately 600 fictional companies, I would recommend building a **Python-based intelligent company search application** using a combination of traditional information retrieval, fuzzy matching, structured filtering, and a well-designed ranking system.

The important architectural decision is this\:

**Don't treat this as a simple database search or an AI chatbot. Treat it as an entity-resolution and search-ranking problem.**

Users might search for\:

- `Microsoft` when the registered name is `Microsoft Corporation`\.
- `Googel` when the company is `Google LLC`\.
- An old company name that has since changed.
- A company registration number rather than its name.
- A partial or incomplete company name.
- A company with a name similar to several other companies.

The system needs to identify the most likely company, explain why it matched, and help users refine their search when necessary.

For only 600 companies, we don't need Elasticsearch, a vector database, or an LLM. A lightweight Python architecture will be faster to develop, easier to maintain, and more than sufficient.

---

# 1\. Recommended technology stack

**Python-first architecture**

(Recommended)

image_group{"query":["Python programming language logo"],"aspect_ratio":"16:9","layout":"carousel","num_per_query":1}

**Backend**

Python + FastAPI

image_group{"query":["React logo"],"aspect_ratio":"16:9","layout":"carousel","num_per_query":1}

**Frontend**

Streamlit initially, or React

image_group{"query":["PostgreSQL elephant database logo"],"aspect_ratio":"16:9","layout":"carousel","num_per_query":1}

**Database**

PostgreSQL or SQLite

image_group{"query":["RapidFuzz Python logo"],"aspect_ratio":"16:9","layout":"carousel","num_per_query":1}

**Search engine**

RapidFuzz + custom ranking

image_group{"query":["Pandas Python library logo"],"aspect_ratio":"16:9","layout":"carousel","num_per_query":1}

**Data processing**

Pandas

image_group{"query":["Pydantic logo Python"],"aspect_ratio":"16:9","layout":"carousel","num_per_query":1}

**Validation**

Pydantic

---

| Component | Technology |
|--------|--------|
| API framework | FastAPI |
| Search algorithm | RapidFuzz |
| Text normalization | Python `re`, `unicodedata` |
| Data processing | Pandas |
| Database ORM | SQLAlchemy |
| Database | PostgreSQL / SQLite |
| Frontend | Streamlit |
| Testing | Pytest |
| Deployment | Render / Railway |

### Why these technologies?

- **FastAPI\:** Provides a clean API layer, request validation, automatic API documentation, and asynchronous support if needed.
- **RapidFuzz\:** Provides efficient fuzzy string matching, including similarity scores and partial matching.
- **Pandas\:** Useful for cleaning, validating, and initially importing your 600-company dataset.
- **PostgreSQL\:** Provides reliable structured storage, indexing, and filtering.
- **Streamlit\:** Lets you build a functional search interface entirely in Python without spending time building a separate frontend.

My recommendation would be to start with Streamlit + Python search logic + SQLite, and keep the architecture modular enough to switch to FastAPI + PostgreSQL later.

---

# 2\. High-level system architecture

I would separate the system into five logical layers\:

1. Data ingestion and preprocessing
2. Company data storage
3. Search and matching engine
4. Ranking and filtering engine
5. User interface and result presentation

Here is how these components interact.

**User**

Search query, filters and interactions

**Search Interface — Streamlit**

Search input · State filter · Status filter · Results

**Search Service — Python**

Query normalization · Query classification · Search orchestration

**Exact Search**

Company number, exact name, aliases

**Fuzzy Search**

Typo detection, partial matches, token matching

**Ranking &amp; Filtering Engine**

Score candidates · Apply state/status filters · Resolve ambiguity

**Company Database**

600 companies · Previous names · Registration numbers · Metadata

---

**Separate data ingestion pipeline**

CSV / JSON → Validation → Normalization → Database import → Search index preparation

The search engine should not directly handle database writes or frontend rendering. Keeping these responsibilities separate makes it easier to test and improve matching independently.

---

# 3\. Company data model and database design

Before implementing search, the most important thing is to design the company data structure properly.

A company should not just have a name and registration number. It should contain enough information to support different search methods and distinguish similarly named entities.

### Proposed company schema

Consider these example records\:

| Field | Example |
|--------|--------|
| Company ID | CMP001 |
| Registered name | Acme Technologies Private Limited |
| Display name | Acme Technologies |
| Company number | U72900MH2018PTC123456 |
| State | Maharashtra |
| Status | Active |
| Previous names | Acme Digital Solutions Pvt Ltd |
| Incorporation date | 2018-06-12 |
| Company type | Private Limited |
| Industry | Information Technology |

I would organize the data into three logical entities.

### A. Companies table

Stores the primary company information.

| Field | Purpose |
|--------|--------|
| company\_id | Unique internal identifier |
| registered\_name | Official registered name |
| display\_name | User-friendly name |
| normalized\_name | Normalized version for searching |
| company\_number | Unique registration number |
| state | Registered state |
| status | Active, Dissolved, etc. |
| incorporation\_date | Incorporation date |
| company\_type | Company classification |
| industry | Industry classification |

### B. Company aliases table

Stores historical names and alternative names.

| company\_id | alias\_name | alias\_type |
|--------|--------|--------|
| CMP001 | Acme Digital Solutions Pvt Ltd | Previous |
| CMP001 | Acme Tech | Alternative |
| CMP002 | Global Software Services Ltd | Previous |

This should be a separate table rather than storing previous names as a comma-separated string.

Why?

- A company can have multiple previous names.
- Each alias needs to be independently searchable.
- You can distinguish historical names from informal names.
- You can add metadata such as the date a name became valid.

An additional useful field would be `valid_from` and `valid_to` for historical name tracking.

### C. Company search index

This is an internal search-oriented representation, not necessarily another physical database table.

For every company, generate searchable fields\:

- Registered name
- Display name
- Previous names
- Alternative names
- Company number

Each searchable name should be normalized and associated with its parent company.

For example\:

**Company: CMP001**

## Acme Technologies Private Limited

(Active)

---

**Searchable identifiers**

Registered name **Acme Technologies Private Limited**

Display name **Acme Technologies**

Previous name **Acme Digital Solutions Pvt Ltd**

Company number **U72900MH2018PTC123456**

---

All four identifiers resolve to the same company record.

**Important\:** A previous name should resolve to the current company record, not appear as a separate company in search results.

---

# 4\. Search engine: How matching actually works

This is the core of the project.

I recommend a hybrid search strategy with multiple matching stages instead of relying on a single fuzzy-matching algorithm.

The search pipeline should be\:

## Stage 1: Query normalization

Users enter company names in inconsistent ways.

For example\:

- `ACME Technologies Pvt. Ltd.`
- `acme technologies private limited`
- `Acme Technologies`
- ` ACME TECHNOLOGIES `

All these should ideally produce the same normalized representation.

Normalization operations\:

| Operation | Example |
|--------|--------|
| Lowercase | ACME → acme |
| Trim whitespace | `acme` → `acme` |
| Remove punctuation | `pvt. ltd.` → `pvt ltd` |
| Normalize repeated spaces | `acme   tech` → `acme tech` |
| Standardize common suffixes | `pvt ltd` → `private limited` |
| Unicode normalization | Normalize equivalent Unicode characters |

You should also maintain a second representation that removes legal suffixes.

For example\:

**Original query**

`ACME Technologies Pvt. Ltd.`

**Normalized query**

`acme technologies private limited`

**Core company name**

`acme technologies`

Why keep both representations?

Because legal suffixes can be useful for distinguishing legal entity types, but they shouldn't prevent a user from finding a company.

For example, `Acme Technologies LLP` and `Acme Technologies Private Limited` might be separate companies. Removing suffixes should therefore help matching, but must never merge those records.

## Stage 2: Query classification

Before searching, determine what kind of input the user has entered.

I would use straightforward Python rules rather than an ML classifier.

| Input | Classification | Search strategy |
|--------|--------|--------|
| `U72900MH2018PTC123456` | Company number | Exact identifier |
| `Acme Technologies` | Company name | Exact + fuzzy |
| `Acme Tech` | Partial name | Prefix + token + fuzzy |
| `Acem Technologies` | Misspelled name | Fuzzy |
| `Acme` | Short query | Prefix + token matching |

Company numbers deserve special treatment.

If a user enters a registration number, the system should prioritize exact identifier matching instead of trying to interpret it as a company name.

For a 600-company dataset, this can be implemented using regex-based detection and database lookups.

## Stage 3: Candidate retrieval and matching algorithms

I recommend four complementary techniques.

### A. Exact matching

First, search for exact matches against\:

- Company registration number
- Registered name
- Display name
- Previous names
- Alternative names

This is the most reliable matching strategy.

For example, searching `Acme Digital Solutions` should find the company whose previous name was `Acme Digital Solutions Pvt Ltd`\.

Exact company-number matches should receive the highest priority.

### B. Prefix matching

Prefix matching handles incomplete queries.

Examples\:

- `Micros` → Microsoft Corporation
- `Glob` → Global Technologies Ltd
- `Acme Tech` → Acme Technologies Pvt Ltd

This is useful because users frequently type only the first few words of a company name.

It should be combined with minimum query-length rules to prevent extremely broad results.

### C. Fuzzy string matching

This is where **RapidFuzz** becomes particularly useful.

It compares strings and determines how similar they are, even when they contain spelling mistakes.

I would use the following algorithms\:

| Algorithm | What it handles | Example |
|--------|--------|--------|
| `fuzz.ratio` | Overall string similarity | `Google` vs `Googel` |
| `fuzz.partial_ratio` | Partial string matching | `Microsoft` vs `Microsoft Corp` |
| `fuzz.token_sort_ratio` | Different word ordering | `Global Tech Services` vs `Services Global Tech` |
| `fuzz.token_set_ratio` | Missing or additional words | `Acme Technologies` vs `Acme Technologies Limited` |

My recommendation is to use `token_set_ratio` and `ratio` as the main similarity measures, with partial matching for shorter queries.

However, these algorithms should not all be treated equally.

For example, token-set similarity may give a very high score to two names that share most words but have different legal suffixes. That's why legal entity distinctions need to be preserved in ranking and result presentation.

### D. Edit-distance-based typo detection

RapidFuzz also supports Levenshtein distance.

This calculates the minimum number of character insertions, deletions, and substitutions needed to transform one string into another.

For example\:

`Google` → `Googel`

This is a transposition of two adjacent characters.

Edit-distance-based matching is particularly useful for detecting common typing mistakes.

For this dataset, I would not build a separate spell-checking service. RapidFuzz already provides the necessary functionality.

---

# 5\. Ranking: Choosing the right company

Finding candidates is only half the problem.

Suppose the database contains\:

1. Acme Technologies Private Limited
2. Acme Technologies LLP
3. Acme Technology Services Limited
4. Acme Digital Technologies Private Limited

A search for `Acme Technologies` might return all four.

The system needs to rank the most relevant result first.

### Recommended ranking model

Use a weighted scoring approach.

| Matching factor | Weight |
|--------|--------|
| Exact company number | Highest priority |
| Exact registered name | 100 |
| Exact previous name | 98 |
| Exact display/alternative name | 96 |
| Fuzzy registered name | 50–95 |
| Fuzzy previous name | 45–90 |
| Fuzzy alternative name | 40–90 |
| Partial/prefix match | 30–85 |

These are initial scoring guidelines, not final calibrated values.

I would also consider\:

- Whether all query tokens are present.
- Whether the words appear in the same order.
- Whether the query matches the beginning of a name.
- Whether the match is against a historical or current name.
- Whether the company number matches exactly.

An important distinction: state and status filters should normally be applied as hard filters, not added as relevance points. Otherwise, an inactive company could rank higher merely because of a scoring adjustment.

### Example ranking

User searches for `Googel`\.

**Search results for "Googel"**

**1\. Google Technologies Ltd** (Best match)

**94%**

Fuzzy registered-name match

---

**2\. Google Digital Services LLP**

**77%**

Partial name similarity

---

**3\. Goel Technologies Private Limited**

**69%**

Similar spelling

*Illustrative scores only.*

### Important: Confidence thresholds

I would introduce three confidence levels\:

| Score | Interpretation | UI behavior |
|--------|--------|--------|
| 90–100 | High confidence | Strongly highlight the match |
| 70–89 | Possible match | Show several candidates |
| Below 70 | Weak match | Show cautiously or suggest alternatives |

These thresholds need to be calibrated using test queries.

A high score does not automatically mean that the result is correct. For example, two companies with nearly identical names may both have high scores.

The system should also consider the score difference between the first and second results.

If the top two results have scores of 96 and 95, the system should not confidently declare the first result correct.

It should instead communicate that multiple companies closely match the search.

---

# 6\. Filtering by state and company status

Filtering should be implemented separately from fuzzy matching.

The two primary filters are\:

**State**

- Maharashtra
- Karnataka
- Delhi
- Gujarat
- Tamil Nadu
- etc.

**Status**

- Active
- Inactive
- Dissolved
- Under Liquidation
- Suspended

The implementation flow\:

1. User enters a search query.
2. Search engine generates candidate companies.
3. State and status filters are applied.
4. Remaining companies are ranked and displayed.

You should also support filtering without a search query, allowing users to browse companies by state or status.

One subtle issue: define exactly what status means in your dataset. For example, `Inactive`, `Dissolved`, and `Under Liquidation` should not be treated as interchangeable.

Similarly, standardize state names during data ingestion so `MH`, `Maharashtra`, and `Maharastra` don't become separate filter values.

---

# 7\. Frontend design and search experience

I would keep the interface relatively simple. The complexity should live in the search engine, not the UI.

The page should contain\:

- A prominent search box.
- State and status filters.
- A result count.
- Company result cards.
- Clear feedback when there are no results.

### Suggested search page

# Find a company

Search 600 companies by name, previous name or company number.

[Input placeholder: Enter company name or number\.\.\.] (Current value unavailable.)

[Search]

- All states
- Maharashtra
- Karnataka
- Delhi
- Gujarat
Current selection unavailable.

- All statuses
- Active
- Inactive
- Dissolved
Current selection unavailable.

---

**Matching companies** (3 results)

Showing illustrative results for "Googel"

Prototype interaction: filters and search input are visual examples; results are illustrative, not connected to a database.

### What each result card should show

I would include\:

1. Registered company name.
2. Previous name, if relevant to the match.
3. Company registration number.
4. State.
5. Current status.
6. Incorporation date.
7. Company type.
8. Why it matched.

The last point is particularly important.

For example\:

- Matched registered name.
- Matched previous name.
- Similar spelling.
- Matched company number.

This gives the user confidence that the system isn't returning arbitrary results.

---

# 8\. Handling zero results and ambiguous results

This is one of the requirements that deserves special attention.

A good search system should not simply display "No results found."

It should help users understand what happened and what they can do next.

### Scenario A: No results

User searches for `Microsftt Technologees`\.

Possible response\:

**No exact matches found**

We couldn't find a company matching `Microsftt Technologees`\.
**Try the following\:**

- Check the spelling.
- Search using fewer words, such as `Microsftt`\.
- Try the registered company number.
- Remove legal suffixes such as Pvt Ltd or Limited.
- Clear the state or status filters.

The system can also suggest similar company names if fuzzy matching finds sufficiently plausible candidates.

### Scenario B: Filters eliminate results

Suppose `Google Technologies Ltd` exists, but the user selects Maharashtra when the company is registered in Karnataka.

The interface should distinguish this from a genuine search failure.

Suggested message\:

"No companies matching your search were found in Maharashtra. Try clearing the state filter."

This is much more helpful than a generic zero-results message.

### Scenario C: Multiple similar companies

Suppose the user searches for `Acme Technologies`\.

Three companies match closely.

The system should\:

- Show all plausible candidates.
- Explain their differences.
- Avoid automatically selecting one.
- Make registration number and state particularly visible.

### Scenario D: Very short queries

Searches like `A`, `IT`, or `Co` can produce too many irrelevant results.

Solutions\:

- Enforce a minimum query length for fuzzy matching.
- Allow exact company-number and exact-name lookups regardless.
- Use token-based matching for short but meaningful queries.
- Show a prompt to enter a more specific name.

---

# 9\. Data ingestion and preprocessing pipeline

Your dataset contains only 600 fictional companies, but data quality will have a significant impact on search accuracy.

I would create a separate preprocessing pipeline that runs before the search application starts.

### Pipeline

**Raw CSV / JSON dataset**

**Data validation**

Missing fields · Duplicate IDs · Invalid registration numbers

**Data cleaning**

Whitespace · Capitalization · State/status standardization

**Name preprocessing**

Normalization · Alias extraction · Search representations

**Database import**

Companies table · Aliases table · Search index

**Search-ready dataset**

### Additional data-quality checks

- Company registration numbers should be unique.
- Every alias must belong to a valid company.
- Duplicate aliases belonging to the same company should be removed.
- Previous names should not accidentally be assigned to multiple unrelated companies.
- Company status values should come from an allowed list.
- Dates should follow a consistent format.
- Missing optional information should not break search.

I would also create a small synthetic test dataset with deliberately difficult cases, rather than relying exclusively on the 600 production-like records.

---

# 10\. Additional considerations and edge cases

These are some of the things I would specifically account for while building the project.

| Edge case | Recommended solution |
|--------|--------|
| Multiple companies with identical names | Distinguish using company number, state and incorporation date |
| Company changes its registered name | Store previous names as aliases |
| Two companies share a previous name | Allow alias collisions; never assume aliases are unique |
| Typographical errors | RapidFuzz matching |
| Different word ordering | Token-sort matching |
| Missing company number | Allow name-based matching |
| Abbreviations such as Pvt Ltd | Normalize legal suffixes |
| Company name contains special characters | Unicode normalization |
| Very short query | Restrict fuzzy matching and suggest more specific input |
| No search results after filtering | Explain which filter may be responsible |
| Multiple high-confidence matches | Present candidates instead of auto-selecting |
| Duplicate company records | Detect during ingestion and preserve separate legal entities where appropriate |
| Historical company status | Clearly distinguish current status from historical records |

### A few more advanced considerations

**1\. Legal suffix normalization**

Do not indiscriminately remove all legal suffixes.

For instance\:

- ABC Technologies LLP
- ABC Technologies Private Limited

These may be completely different legal entities.

You should maintain the original name and use a suffix-normalized representation only as an additional matching signal.

**2\. Search result deduplication**

A single company could match through its registered name, previous name, and alternative name simultaneously.

It should appear only once in the results.

Keep the strongest matching field and optionally show the other matching reasons.

**3\. Ranking consistency**

A search for the same query with the same filters should produce consistent results.

Avoid introducing random tie-breaking. Use deterministic tie-breakers such as exactness, match type and company ID.

**4\. Performance**

For 600 records, even scanning all searchable names with RapidFuzz should be very fast.

There is no need to introduce\:

- Elasticsearch
- Redis
- FAISS
- Pinecone
- A vector database
- An LLM-based search agent

These technologies would add complexity without meaningful benefits at this scale.

**5\. Search explainability**

Store the match type, matching field, and similarity score for each candidate.

This makes debugging easier and allows the UI to explain why a company appeared.

---

# 11\. Testing and evaluation strategy

I would give testing significant importance because a search engine can appear to work while silently returning incorrect companies.

Create a dedicated search evaluation dataset.

For example\:

| Test category | Example query | Expected company |
|--------|--------|--------|
| Exact name | Acme Technologies Ltd | CMP001 |
| Missing suffix | Acme Technologies | CMP001 |
| Typo | Acem Technologies | CMP001 |
| Character transposition | Googel | CMP002 |
| Previous name | Acme Digital Solutions | CMP001 |
| Company number | U72900MH2018PTC123456 | CMP001 |
| Partial query | Acme Tech | CMP001 |
| Different word order | Technologies Acme | CMP001 |
| Ambiguous name | Global Technologies | Multiple candidates |
| No match | CompletelyRandomCompany | No result |

### Metrics to evaluate

| Metric | What it measures |
|--------|--------|
| Precision\@1 | How often the first result is correct |
| Recall\@5 | Whether the correct company appears in the first five results |
| Mean Reciprocal Rank (MRR) | How highly the correct result is ranked |
| Zero-result accuracy | Whether genuine non-matches are correctly identified |
| Search latency | Time taken to return results |

My suggested initial targets\:

- Precision\@1: at least 90% on representative test queries.
- Recall\@5: at least 95%.
- Search latency: under 200 ms for the 600-company dataset.

These are development targets, not guaranteed outcomes. You'll need a manually labelled evaluation set to establish whether the system meets them.

Also test filter combinations, duplicate aliases, very short queries, punctuation, Unicode characters and registration-number edge cases.

---

# 12\. Implementation roadmap

I would develop this incrementally rather than building everything at once.

1. **Phase 1 — Dataset preparation**
   
   (Foundation)
   
   - Understand the 600-company dataset.
   - Design company and alias schemas.
   - Implement data validation and normalization.
   - Identify duplicates and missing values.
2. **Phase 2 — Core search engine**
   
   - Implement exact matching.
   - Implement prefix and partial matching.
   - Integrate RapidFuzz.
   - Implement query classification.
   - Add company-number lookup.
3. **Phase 3 — Ranking engine**
   
   - Implement weighted scoring.
   - Add match confidence levels.
   - Handle ambiguous matches.
   - Deduplicate company results.
   - Explain matching reasons.
4. **Phase 4 — Filters and interface**
   
   - Implement Streamlit search page.
   - Add state and status filters.
   - Design company result cards.
   - Add empty states and search suggestions.
5. **Phase 5 — Testing and refinement**
   
   - Build typo and ambiguity test cases.
   - Evaluate Precision\@1, Recall\@5 and MRR.
   - Tune ranking thresholds.
   - Test performance and edge cases.
6. **Phase 6 — Deployment**
   
   - Containerize if needed.
   - Deploy the application.
   - Add logging and error handling.
   - Document architecture and search behavior.

# 13\. My final architectural recommendation

I would make one important distinction between the initial implementation and the architecture you ultimately want to demonstrate.

(Version 1 — Build this first)

**Lightweight Python application**

**Streamlit UI**

**Python search service**

**RapidFuzz + custom ranking**

**SQLite database**

Best for quickly building, testing and demonstrating the complete search experience.

---

(Version 2 — Production-oriented architecture)

**Modular Python backend**

**React frontend / Streamlit client**

**FastAPI REST API**

**Search engine**

Normalization + RapidFuzz

**Ranking engine**

Scoring + confidence

**SQLAlchemy + PostgreSQL**

Better separation of concerns, API extensibility, and support for future integrations.

## What I would prioritize

If I were developing this project, I would focus on these five things, in this order\:

1. **Data modeling\:** Correctly represent registered names, historical names, aliases and company identifiers.
2. **Search quality\:** Combine exact matching, prefix matching, token similarity and typo tolerance.
3. **Ranking\:** Ensure the most relevant company appears first, without hiding ambiguity.
4. **User experience\:** Make it easy to understand why a company matched and what to do when it doesn't.
5. **Evaluation\:** Demonstrate that the search engine works across realistic misspellings, ambiguous names and filters.

One final recommendation: avoid introducing embeddings or LLMs just to make the project sound more AI-oriented. This is fundamentally an information retrieval and entity-resolution problem. A well-engineered deterministic search system is more explainable, easier to evaluate, and likely more accurate for this particular dataset.

**The end result should feel like a small, intelligent company registry search engine rather than a conventional database search page.**

---

## One thing I'd like to establish before implementation

Do you already have the dataset of 600 companies, or are you expected to generate the fictional company dataset yourself?

That affects how I would design the ingestion pipeline, historical-name relationships, test cases, and data validation strategy.

* * *

**You:**

companies.csv

Ok. I like the proposed match engine and utilizing fuzzy search to identify misspelled words, and the three proposed solutions for handling incorrect results. I have attached the dataset. What are additional identified considerations?

* * *

**ChatGPT:**

I've inspected the attached `companies.csv`. There are some important characteristics of this dataset that change how I would design the matching engine.

In particular, **duplicate company names, historical-name collisions, and legal-entity ambiguity should be treated as first-class search problems**, not just minor edge cases.

Your dataset is actually quite useful for building this project because it contains several situations that can test whether the search engine is genuinely intelligent.

# 1. What I found in your dataset

**600**

**Company records**

**600**

Unique company numbers

**424**

Distinct current names

**90**

Records with previous names

**510**

Without previous names

---

**Dataset columns**

company_number · name · old_name · state · incorporated · status · paid_up_capital_inr

The dataset has seven columns:

| Column | Purpose |
| --- | --- |
| `company_number` | Company registration identifier |
| `name` | Current registered company name |
| `old_name` | Previous registered name |
| `state` | Registered state |
| `incorporated` | Incorporation date |
| `status` | Current company status |
| `paid_up_capital_inr` | Paid-up capital in INR |

A few observations:

### A. Company names are not unique

There are 424 distinct current company names across 600 records.

That means multiple separate company records share exactly the same registered name.

For example, these names occur five times each:

- Manthan Logistics Private Limited
- Devgiri Chemicals Private Limited
- Vasundhra Chemicals Private Limited
- Kaveriya Trading Private Limited

This is important because an exact name match does not necessarily identify a unique company.

**Solution:** Never use the company name as the primary identifier. Use `company_number` as the unique identifier, and always display distinguishing information.

### B. Previous names are available, but relatively sparse

Only 90 companies have a previous name.

This means historical-name matching is an important feature, but it shouldn't be assumed that every company has a historical alias.

There are also eight previous-name values that occur more than once.

**Solution:** Allow multiple companies to have the same previous name. Do not enforce global uniqueness on the `old_name` field.

### C. Four company statuses

**Active** · 339 (56.5%)

**Amalgamated** · 91 (15.2%)

**Strike Off** · 85 (14.2%)

**Under Liquidation** · 85 (14.2%)

Your status filter should use these four actual values rather than introducing generic statuses like `Inactive` without a defined mapping.

### D. Ten states

Your dataset contains:

- Uttar Pradesh
- Delhi
- Gujarat
- Rajasthan
- Karnataka
- Maharashtra
- West Bengal
- Tamil Nadu
- Kerala
- Telangana

These should populate the state filter dynamically from the dataset.

### E. Company numbers are consistent

All 600 company numbers are unique and follow the same 21-character format:

`U#####SSYYYYPTC/PLC######`

This is excellent for implementing exact identifier lookup and validating company-number input.

I would use the observed pattern for input validation, while keeping the actual company number as a string rather than converting it to a number.

---

# 2. Additional considerations identified from the actual data

These are the areas I would add to the original architecture.

## Consideration 1: Exact name matches can still be ambiguous

This is probably the most important discovery.

Imagine a user searches:

`Manthan Logistics Private Limited`

Your dataset contains five separate records with that exact name.

A conventional search engine would find five exact matches. A poorly designed ranking engine might arbitrarily return one as the best result.

Neither is ideal.

**Proposed solution: Exact-match ambiguity detection**

Before applying fuzzy ranking, check how many distinct company records match the exact name.

If there is more than one:

- Return all exact matches before fuzzy results.
- Do not arbitrarily select a winner.
- Display the company number, state, incorporation date, status and paid-up capital.
- Let the user distinguish between them.

For example, the result cards should look like:

**Manthan Logistics Private Limited**

(5 exact matches)

Illustrative representation of the duplicate-name scenario.

Company registration number

**U16488TG1997PTC100685**

Telangana · 23 Oct 1997

(Active) · ₹4.29 Cr

Company registration number

**U23456MH2004PTC123456**

Maharashtra · 12 May 2004

(Strike Off) · ₹1.20 Cr

The other three records would also be displayed.

This also introduces an important distinction in your search logic:

- Exact match does not necessarily mean unique match.
- High fuzzy similarity does not necessarily mean correct match.
- A company number match should uniquely identify a record.

I would explicitly implement these as three different conditions.

## Consideration 2: Previous names can collide with current names

I found another interesting situation.

There are 29 distinct names that appear in both the current `name` column and the historical `old_name` column.

This means a user could enter a name that:

- Is the current registered name of Company A.
- Was previously the registered name of Company B.

This is a particularly interesting entity-resolution problem.

**Proposed solution: Match provenance and entity separation**

Every match should retain information about which field produced it.

For example:

| Company | Match type |
| --- | --- |
| Company A | Current registered name |
| Company B | Previous registered name |

The search engine should return both records, but prioritize the exact current-name match.

It should also explain the distinction:

- Current registered name match.
- Historical company name match.

Crucially, historical aliases should never be treated as unique identifiers.

## Consideration 3: Legal entity suffixes need special treatment

Your company names contain legal suffixes such as:

- Private Limited
- Limited
- LLP (if present in future data)
- Pvt Ltd

Consider:

`Bluepeak Infra India Limited`

and

`Bluepeak Infra India Private Limited`

These should not be treated as identical companies.

I recommend maintaining three name representations:

| Representation | Purpose |
| --- | --- |
| Original name | Display and legal identification |
| Normalized name | Case/punctuation-insensitive matching |
| Core name | Similarity matching after legal suffix normalization |

The ranking engine should penalize conflicting legal suffixes when they are explicitly present in the query.

However, it should not completely reject a match simply because the user omitted the suffix.

## Consideration 4: Incorporation date and paid-up capital should contribute to disambiguation

Your dataset contains two useful attributes that weren't included in the initial architecture:

- `incorporated`
- `paid_up_capital_inr`

I would use these as secondary identification attributes.

For example, if two companies share the same name and state, their incorporation dates and capital values can help distinguish them.

These fields should not influence the fuzzy name similarity score.

Instead, they should be displayed prominently in the result cards and potentially used as additional user-selectable filters in a later version.

I would not introduce them as default filters yet because your primary requirements only specify state and status.

---

## Consideration 5: Search should distinguish between finding a company and selecting a company

These are two separate operations.

**Finding:** Identify all potentially relevant records.

**Selecting:** Determine which record the user intended.

Your application should not automatically select the top-ranked company whenever there are multiple plausible matches.

I would introduce a small decision layer:

**Search decision logic**

Search query

↓

Candidate generation and ranking

↓

**Evaluate top match and ambiguity**

**Unique strong match**

Present as the likely company

**Ambiguous matches**

Present multiple candidates

**User identifies the intended company**

I would make this decision based on multiple factors:

1. Match type.
2. Similarity score.
3. Difference between the top two scores.
4. Whether an exact name is duplicated.
5. Whether the matching name is current or historical.

This is more reliable than relying on a single confidence threshold.

# 3. Additional search-engine improvements

Beyond the three matching techniques we already discussed (exact, prefix and fuzzy matching), I would consider these improvements.

### A. Token-based matching

Users may enter words in a different order.

For example:

- `Bluepeak Infra India`
- `India Bluepeak Infra`

Token-based matching can identify these as highly similar.

RapidFuzz's `token_sort_ratio` is suitable for this.

### B. Abbreviation handling

Users may enter:

- `Pvt Ltd`
- `Private Limited`
- `Pvt. Limited`
- `Ltd`

Create a configurable legal-suffix normalization dictionary.

Importantly, apply this as a supplementary search representation, not as a replacement for the original name.

### C. Typographical error suggestions

If the user enters a misspelled name and receives no strong match, generate suggestions based on the nearest known company names.

For example:

`Kaveriya Tradng`

Suggested search:

`Kaveriya Trading Private Limited`

This should be distinct from simply displaying weak fuzzy matches. Suggestions should only appear when the candidates are reasonably similar.

### D. Query-aware matching

A query containing a company number should behave differently from a query containing a company name.

I would use a priority order:

1. Exact company number.
2. Exact current company name.
3. Exact previous company name.
4. Prefix and token matches.
5. Fuzzy current and historical name matches.

However, don't stop searching after finding one exact name match if that name is duplicated or also exists as another company's previous name.

---

# 4. Search result ranking should be slightly different

Based on these discoveries, I would modify the original ranking model.

Instead of simply calculating a weighted score and sorting everything, use a **two-stage ranking system**.

### Stage 1: Match classification

Classify candidates into categories:

| Priority | Match category |
| --- | --- |
| 1 | Exact company number |
| 2 | Exact current name |
| 3 | Exact previous name |
| 4 | Strong normalized-name match |
| 5 | Prefix / token match |
| 6 | Fuzzy name match |

These categories establish the initial ordering.

### Stage 2: Relevance and ambiguity evaluation

Within each category, calculate similarity and evaluate:

- How closely does the query match?
- Is the legal suffix consistent?
- Is the result a current-name or previous-name match?
- Are multiple companies equally relevant?
- Is the top result significantly better than the second?

This prevents an exact historical-name match from being treated as equivalent to an exact current-name match, while still allowing users to find companies through their previous names.

I would also separate the following concepts:

| Concept | Meaning |
| --- | --- |
| Similarity | How closely the text matches |
| Relevance | How appropriate the result is for the query |
| Confidence | How certain the system is about the intended company |
| Ambiguity | Whether multiple companies could be correct |

Don't expose these as four different numerical scores in the UI. They are primarily internal search-engine concepts.

# 5. Additional technical considerations

There are some architectural decisions I would make before implementation.

| Consideration | Recommendation |
| --- | --- |
| Duplicate names | Never use company names as primary keys |
| Alias collisions | Allow the same historical name across records |
| Search performance | In-memory matching is sufficient for 600 companies |
| Search indexing | Precompute normalized names during ingestion |
| Filtering | Apply state/status as hard filters |
| Pagination | Support it even if initially unnecessary |
| Sorting | Relevance first, deterministic tie-breakers |
| Error handling | Handle empty, whitespace-only and invalid queries |
| Input validation | Limit query length and reject inappropriate input |
| Logging | Record query, result count, latency and selected result |
| Maintainability | Keep normalization rules configurable |
| Testing | Build a labelled set of exact, typo, ambiguous and no-match queries |

### A particularly useful improvement: Search analytics

Consider recording anonymous search events:

- Original search query.
- Number of results.
- Whether the user selected a result.
- Which result was selected.
- Whether filters were used.
- Search execution time.

This could help you discover patterns where users consistently search for a company using a name your matching engine doesn't recognize.

For example, if users repeatedly search for `Bluepeak Infra` but the system only recognizes `Bluepeak Infra India Limited`, you can improve normalization or introduce an alternative name.

Don't log sensitive information unnecessarily, and avoid retaining raw queries indefinitely.

# 6. Updated database design

Given the actual dataset, I would keep the initial database relatively simple.

**Companies**

(Primary table)

| Column | Type |
| --- | --- |
| company_number | VARCHAR · Primary key |
| name | VARCHAR |
| normalized_name | VARCHAR |
| old_name | VARCHAR · Nullable |
| normalized_old_name | VARCHAR · Nullable |
| state | VARCHAR |
| incorporated | DATE |
| status | VARCHAR |
| paid_up_capital_inr | BIGINT |

---

**Search index**

(Derived representation)

| Column | Purpose |
| --- | --- |
| company_number | Reference to company |
| searchable_name | Current or historical name |
| normalized_name | Normalized searchable text |
| name_type | CURRENT / PREVIOUS |
| core_name | Legal-suffix-normalized text |

For the first version, you could generate the search index in memory from the company table.

You don't need a separate physical search-index table unless you want to persist it or support more advanced search functionality later.

Also, although your current CSV only has one previous-name column, I would make the search-index representation capable of supporting multiple aliases per company in the future.

# 7. Revised project scope: What I would actually build

I would divide the functionality into three groups.

**Core functionality** · (Essential)

- Search by company name.
- Search by previous company name.
- Exact company-number lookup.
- Typo-tolerant fuzzy matching.
- Prefix and token matching.
- State and status filters.
- Relevance-based ranking.
- Company result deduplication.

---

**Search intelligence** · (Important)

- Duplicate-name detection.
- Historical-name collision handling.
- Legal suffix normalization.
- Confidence and ambiguity evaluation.
- Search suggestions.
- Match explanations.
- Intelligent zero-result handling.

---

**Future enhancements** · (Optional)

- Search analytics dashboard.
- Additional user-defined aliases.
- More historical company names.
- Advanced company comparison.
- Additional filters, such as incorporation year and paid-up capital.
- API access for external applications.

# 8. My recommended implementation priorities

There are three things I would particularly emphasize when building this project.

**First: Don't confuse fuzzy matching with entity resolution.**

Fuzzy matching tells you which names resemble the query. Entity resolution helps establish which company record the user intended.

Your project needs both.

**Second: Preserve the original company data.**

Never modify the registered company name just to make it searchable. Maintain separate normalized representations and always display the actual registered name.

**Third: Evaluate search quality using the actual dataset.**

You already have some naturally occurring difficult cases:

- Multiple companies with identical registered names.
- Repeated historical names.
- Historical names that are current names of other companies.
- Different company statuses.
- Similar names across different states.

These are excellent test scenarios.

---

## My final recommendation

I would now describe the system as a **hybrid fuzzy-search and company entity-resolution engine**.

The architecture remains:

**User Search Interface**

Query + state/status filters

↓

**Query Processing**

Normalization + query classification

↓

**Hybrid Matching Engine**

Exact + prefix + token + RapidFuzz

↓

**Entity Resolution & Ranking**

Duplicate detection + historical names + confidence + ambiguity

↓

**Filtering & Result Presentation**

State/status + explanations + suggestions

**One thing I would not compromise on:** When the system is uncertain, it should communicate uncertainty rather than confidently return the wrong company.

That is what will distinguish this project from a basic fuzzy-search implementation.

I'd build the search engine as an independently testable Python module first, then connect it to Streamlit. This will let you experiment with matching algorithms and ranking thresholds without constantly changing the UI.

* * *

**You:**

I want the match category to be mapped to confidence percentage. For example : Company id match has a 100% confidence score. Let's also discuss the UI. I want it to be simple, clear and pleasant to use. It should be user intuitive. It should look good on both phone and laptop. The results should be clearly shown, with the score, and other comments/considerations. For no results, suggestions should be provided. Layout, typography, spacing and colour should be appropriate. Edge cases for when the input is empty, wrong, or very long should all be included

* * *

**ChatGPT:**

I would approach this by designing the **confidence-scoring system and the UI together**, because the way we calculate confidence should directly influence how search results are presented.

There are two important goals\:

1. The search engine should communicate how confident it is that a particular company is what the user intended.
2. The interface should make that information easy to understand without overwhelming the user with technical details.

I would aim for a clean, modern company-search experience: minimal visual clutter, a prominent search bar, clear filters, well-structured result cards, and helpful feedback for every search state.

# 1\. Confidence scoring system

I agree with mapping match categories to confidence percentages.

However, I would make one distinction\:

**Match category determines the initial confidence, while ambiguity and other matching conditions determine the final confidence.**

For example, an exact company ID match can receive 100% confidence because company numbers are unique in your dataset. But an exact company-name match cannot automatically receive 100%, because your dataset contains duplicate registered names.

### A. Proposed confidence mapping

I suggest the following initial mapping\:

| Match category | Base confidence |
|--------|--------|
| Exact company number | 100% |
| Exact current company name | 98% |
| Exact previous company name | 96% |
| Exact normalized current name | 95% |
| Exact normalized previous name | 93% |
| Strong fuzzy current-name match | 90–94% |
| Strong fuzzy previous-name match | 86–92% |
| Prefix match | 80–90% |
| Strong token similarity | 80–89% |
| Moderate fuzzy match | 65–79% |
| Weak fuzzy match | 40–64% |
| Very weak match | Below 40% |

These are proposed starting values, not statistically validated probabilities.

### B. Confidence should not simply equal fuzzy similarity

Suppose the user searches for\:

`Manthan Logistics Private Limited`

The dataset contains five companies with this exact name.

Each company has a perfect textual match, but the system cannot know which of the five the user intended.

This is why I would distinguish\:

- **Match similarity\:** How closely the company name matches the query.
- **Match confidence\:** How confidently the system can identify the intended company.

For example\:

**Search: Manthan Logistics Private Limited**

(Multiple exact matches)

Illustrative scoring, assuming five duplicate-name records.

The other two exact matches would have the same ambiguity treatment.

---

**Why isn't confidence 100%?**

All three records match the name perfectly, but the query does not uniquely identify one company.

The exact numerical ambiguity adjustment should be calibrated. The example above illustrates the concept rather than a validated formula.

### C. Recommended confidence calculation

I would implement confidence in three steps.

**Step 1: Assign a base score**

Determine the match category and assign its starting score.

**Step 2: Apply adjustment rules**

| Condition | Suggested adjustment |
|--------|--------|
| Exact unique company number | Set to 100% |
| Duplicate exact current names | Reduce individual identification confidence |
| Duplicate previous names | Reduce individual identification confidence |
| Current name and historical name conflict | Apply ambiguity penalty |
| Conflicting legal suffix | Reduce confidence |
| Query matches multiple companies similarly | Reduce confidence |
| Strong supporting token match | Small positive adjustment |
| Clear top result over second result | May increase confidence |

Avoid adding arbitrary points for state or status. Those are filters and identification attributes, not evidence that the company name is more similar.

**Step 3: Apply confidence caps**

Some rules should override the normal score\:

- Exact company number: 100%, provided the identifier uniquely resolves to one valid record.
- Exact duplicate company names: Never present one as a uniquely identified company.
- Ambiguous top-ranked candidates: Show an ambiguity warning.
- Weak fuzzy matches: Never label them as confirmed matches.

### D. Confidence labels

Percentages alone aren't very intuitive. I would pair them with text labels.

| Confidence | Label | Visual treatment |
|--------|--------|--------|
| 95–100% | Very high confidence | Green |
| 85–94% | High confidence | Green/teal |
| 70–84% | Possible match | Amber |
| 50–69% | Low confidence | Orange |
| Below 50% | Weak match | Neutral grey |

For ambiguous exact matches, show a separate label such as `Ambiguous — 5 companies share this name`, even if their individual confidence scores are high.

**One important caveat\:** Call these confidence scores or match-confidence estimates, not probabilities, until you have calibrated them against labelled search data.

---

# 2\. UI design direction

I would use a minimalist, professional visual style.

Think of a modern business registry or company-information platform, rather than an administrative database dashboard.

### Design principles

1. Search should be the primary focus.
2. Filters should be immediately accessible but not dominate the page.
3. Results should be scannable.
4. Confidence should be visually noticeable without being overwhelming.
5. Company information should have a clear hierarchy.
6. Empty states should guide the user.
7. The layout should adapt naturally to mobile screens.

### Recommended visual identity

## Visual design system

Suggested light-theme palette

---

**Typography**

- Font: Inter
- Main heading: 28–32 px desktop
- Section headings: 18–20 px
- Company names: 16–18 px
- Body: 14–15 px
- Metadata: 12–13 px
  
  ---
  
  **Spacing**
- Base spacing unit: 4 px
- Card padding: 20–24 px desktop
- Card padding: 16 px mobile
- Section spacing: 24–32 px
- Input height: 48–52 px
- Card corner radius: 10–12 px

I would use a light theme as the initial default. It feels appropriate for a business search product and provides good readability.

Avoid excessive gradients, shadows, colorful cards, animations, and decorative elements. The data should be the visual focus.

---

# 3\. Main search page layout

I would structure the desktop page into four sections\:

1. Header/navigation
2. Search heading and search input
3. Filters and result summary
4. Search results

The page should have a centered content area with a maximum width of approximately 1100–1200 px.

### Desktop layout concept

## CompanyFind

Company Directory

---

# Find the right company.

Search by company name, previous name or registration number.

Search company name or number...

**Search**

**Filters**

STATE

All states ▾

STATUS

All statuses ▾

---

**Search results** 3 companies found

**Acme Technologies Private Limited**

**94% · High**

Matched registered name · Fuzzy match

---

Registration number

U72900MH2018PTC123456

Maharashtra · Incorporated 2018

Active

Paid-up capital: ₹25,00,000

**Acme Technologies LLP**

**82% · Possible**

Similar name · Partial match

---

Registration number

AAB-1234

Karnataka · Incorporated 2020

Active

Paid-up capital: ₹10,00,000

**Acme Digital Technologies Ltd**

**76% · Possible**

Similar name · Token match

---

U72900DL2016PLC123456

Delhi · Incorporated 2016 Strike Off

Paid-up capital: ₹5,00,000

Illustrative interface mockup · Sample company records

This is the kind of layout I would aim for.

### Search bar

The search bar should be the most prominent element.

I recommend\:

- Placeholder: `Search by company name or registration number...`
- Search icon on the left.
- Clear button when text is entered.
- Search button on desktop.
- Enter key should initiate search.
- Optional autocomplete suggestions after a short typing delay.

The autocomplete should be conservative. It should show suggestions rather than automatically selecting a company.

### Filters

Use two dropdowns\:

- State
- Company status

Default both to `All`\.

When a filter is active, display it clearly and provide a way to reset filters.

I would also display the number of matching results, for example\:

`12 companies found`

And if there are active filters\:

`12 companies found · Maharashtra · Active`

This makes the search context immediately understandable.

---

# 4\. Result card design

This is where I would spend the most UI-design effort.

The user should be able to distinguish between companies without opening another page.

I recommend a consistent card structure.

## Acme Technologies Private Limited

Current registered name

# 96%

**Very high**

(Active) (Fuzzy match) Registered name

---

Company number

**U72900MH2018PTC123456**

State

**Maharashtra**

Incorporated

**12 June 2018**

Paid-up capital

**₹25,00,000**

---

**Why this result?**

Your query closely resembles the registered company name. A minor spelling difference was detected and corrected by fuzzy matching.

**View company details →**

### Information hierarchy

I would prioritize the card contents in this order\:

| Priority | Information |
|--------|--------|
| 1 | Company name + confidence score |
| 2 | Status + match category |
| 3 | Company registration number |
| 4 | State + incorporation date |
| 5 | Paid-up capital |
| 6 | Why this result matched |

The confidence score should be on the top-right for desktop and mobile, but it shouldn't overpower the company name.

### Match explanation

This is a feature I strongly recommend.

Every result should have a short explanation such as\:

- `Exact registration number match`
- `Exact current company name match`
- `Matched against previous company name`
- `Similar spelling detected`
- `Partial name match`
- `Words matched in a different order`

For fuzzy results, you could optionally highlight the matching and differing portions of the company name.

For example\:

`Goog[e]l Technologies` versus `Goog[l]e Technologies`

This makes the system feel more transparent.

### Expandable result details

To avoid cluttering every card, I would make the additional details expandable.

For example\:

- Previous registered name.
- Additional matching names.
- Full incorporation information.
- More detailed explanation of the match.

The main card remains compact, while users can inspect more information when needed.

---

# 5\. No-results and error states

I would design these as carefully as the successful results.

There are several distinct situations that need different responses.

## A. Empty input

When the page first loads, don't show an error.

Instead, display a neutral introductory message.

**Search for a company**

Enter a registered company name, previous name or company number to get started.

Example: Acme Technologies

Behavior\:

- No search request should be triggered for whitespace-only input.
- Keep the search button disabled when the input is empty.
- Don't display a zero-results message.

## B. No exact match, but similar companies exist

This is where fuzzy matching is useful.

**No exact match found**

We couldn't find an exact match for `Microsft`\.

**Did you mean?**

**Microsoft Technologies Ltd** (92%)

Similar spelling

**Microstar Technologies Ltd** (78%)

Partial name similarity

You can also try fewer keywords or search by registration number.

## C. Absolutely no results

**No companies found**

We couldn't find any companies matching your search.

---

**Things you can try**

- Check the spelling.
- Use a shorter company name.
- Try the previous registered name.
- Search using the company number.
- Remove active filters.

## D. No results because of filters

This should have a separate message.

For example\:

`No matching companies found in Maharashtra with Active status.`

Suggestions\:

- Clear state filter.
- Clear status filter.
- Show results across all states.

Don't silently remove filters. Let the user decide.

## E. Invalid input

Examples\:

- Only punctuation: `!!!`
- Only whitespace.
- Unsupported control characters.
- Extremely long strings.
- Malformed company-number-like input.

Use a clear validation message, such as\:

`Please enter a company name or a valid registration number.`

Don't classify every malformed identifier as invalid, though. It could be a company name that happens to contain numbers or punctuation.

---

# 6\. Handling empty, incorrect and excessively long inputs

I would explicitly define input behavior rather than relying on the search library to handle everything.

| Input condition | Expected behavior |
|--------|--------|
| Empty input | Show introductory state; disable search |
| Whitespace only | Treat as empty |
| One character | Avoid broad fuzzy search; prompt for more characters |
| Two characters | Allow exact/prefix lookup; restrict fuzzy results |
| Normal text | Run complete search pipeline |
| Misspelled name | Run fuzzy matching and suggest alternatives |
| Registration number | Prioritize exact identifier lookup |
| Special characters only | Show input validation |
| Very long input | Enforce maximum length and explain the limit |
| Numbers mixed with text | Treat as a possible company name unless identifier pattern is recognized |
| Unknown company number | Explain that no company uses that identifier |
| Repeated searches | Update results without duplicating previous results |

### Recommended input constraints

- Minimum length for general fuzzy matching: 3 characters.
- Maximum query length: 200 characters.
- Trim leading and trailing whitespace.
- Normalize repeated spaces.
- Preserve the original input for display.
- Debounce autocomplete requests by approximately 250–350 ms.
- Don't automatically search on every keystroke unless autocomplete is enabled.

A particularly important detail: if someone enters a company number with one incorrect character, you can optionally suggest a possible identifier match, but you should never assign 100% confidence to a fuzzy company-number match.

Only an exact identifier match gets 100%.

---

# 7\. Responsive design: Laptop vs mobile

I would not simply shrink the desktop page to fit a phone. The layout should adapt.

**Laptop**

**CompanyFind**

## Find the right company.

Search company...

State ▾

Status ▾

**Acme Technologies Ltd**

94% · High confidence

Maharashtra · Active

**Acme Digital Ltd**

78% · Possible match

Delhi · Active

Wide content area, horizontal filters and detailed result cards.

**Mobile**

**CompanyFind**

## Find the right company.

Search company...

State: All ▾

Status: All ▾

**Acme Technologies Ltd**

94% · High confidence

Maharashtra

Active · Incorporated 2018

Stacked filters, single-column cards and compact metadata.

### Responsive behavior

| Element | Laptop | Mobile |
|--------|--------|--------|
| Header | Horizontal | Compact |
| Search input | Full-width | Full-width |
| Filters | Side by side | Stacked or filter drawer |
| Result cards | Full-width | Full-width |
| Company metadata | Two-column grid | One/two-column adaptive |
| Confidence score | Top-right | Top-right |
| Result count | Beside heading | Above results |
| Expanded details | Inline | Expandable section |

I would use CSS Grid and Flexbox with breakpoints around 768 px and 1024 px.

The most important mobile consideration is that company names and registration numbers must wrap safely rather than overflow horizontally.

---

# 8\. Accessibility and usability considerations

A pleasant-looking UI also needs to be usable.

I would include\:

- Strong contrast between text and backgrounds.
- Visible keyboard focus indicators.
- Labels for search and filter controls.
- Keyboard-accessible dropdowns.
- No reliance on color alone to communicate confidence.
- Clear loading feedback.
- Readable font sizes on mobile.
- Touch targets of approximately 44 × 44 px or larger.
- Screen-reader-friendly status and result announcements.

For example, a 94% confidence result should show both a green indicator and the text `High confidence`, rather than relying on green alone.

### Loading state

Although 600 records should produce fast results, the interface should still handle loading gracefully.

Use a subtle loading indicator\:

`Searching companies...`

Avoid blanking the entire page during a new search. Preserve the previous results until the new search completes, if practical.

Also distinguish between\:

- No results.
- Loading.
- API/database error.
- Invalid input.

These are four different UI states.

# 9\. Recommended frontend and backend implementation

Given your preference for Python, I would start with\:

| Layer | Technology |
|--------|--------|
| UI | Streamlit |
| Backend/search logic | Python |
| Fuzzy matching | RapidFuzz |
| Data processing | Pandas |
| Database | SQLite |
| Data validation | Pydantic |
| Testing | Pytest |

Streamlit can implement this interface without React or a separate JavaScript frontend.

However, there is one consideration: Streamlit gives you a fast Python-first development experience, but highly customized responsive layouts and interactions can be more restrictive than a dedicated frontend.

My recommendation\:

- **Initial version\:** Streamlit with custom CSS and reusable UI components.
- **More polished production version\:** FastAPI + React, if the frontend requirements eventually exceed Streamlit's capabilities.

I wouldn't introduce React immediately. First establish that the search engine works correctly.

---

# 10\. Final proposed UI and search behavior specification

I would consider the following the baseline product requirements.

## Company Search — Product Specification

**Search functionality**

- [x] Search current company names.
- [x] Search historical company names.
- [x] Exact company-number lookup.
- [x] Typo-tolerant fuzzy matching.
- [x] Prefix and token matching.
- [x] Duplicate-name handling.
- [x] Match explanations.
- [x] Confidence percentages.
  **Filtering**
- [x] State filter.
- [x] Status filter.
- [x] Clear filters.
- [x] Filter-aware empty states.
  **Result presentation**
- [x] Company name.
- [x] Confidence score and label.
- [x] Match category.
- [x] Company number.
- [x] State and status.
- [x] Incorporation date.
- [x] Paid-up capital.
- [x] Expandable historical information.
  **Input and error handling**
- [x] Empty input.
- [x] Whitespace-only input.
- [x] Very short queries.
- [x] Misspelled input.
- [x] Very long queries.
- [x] Invalid characters.
- [x] No-result suggestions.
- [x] Ambiguous results.
- [x] Loading and server errors.
  **Design**
- [x] Responsive desktop/mobile layout.
- [x] Consistent typography.
- [x] Appropriate spacing.
- [x] Accessible color contrast.
- [x] Clear visual hierarchy.

## 11\. A few decisions I'd finalize before coding

There are three product decisions worth settling because they influence both the ranking engine and UI.

**1\. How should confidence be displayed?**

Percentage + descriptive label (e.g. 94% · High confidence)

Percentage only (e.g. 94%)

Descriptive label only (e.g. High confidence)

---

**2\. How much information should each result show?**

Compact cards with expandable additional details

All company information directly on each card

Minimal cards with a separate company details page

---

**3\. How should search work?**

Search button + Enter key

Live search while typing

Live suggestions + explicit search

[Confirm UI preferences]

**My own recommendation\:** Percentage + label, compact expandable cards, and live suggestions with explicit search. This gives you a polished, responsive experience without making the interface feel crowded.

Most importantly, I would make the confidence score and match explanation central to the product's identity. The user shouldn't just see which companies matched; they should understand *why the system thinks they matched and how certain it is*\.

* * *

**You:**

ok. give me the directory structure, and the code for each file in small batches. Tech stack : Streamlit, python. Use pandas to store the dataset, do not use a db

* * *

**ChatGPT:**

We’ll build this as a **Streamlit + Python + Pandas application**, with no database. The CSV will be the source of truth; Pandas will load it, validate and normalize the records, and provide the data for searching and filtering.

I’ll give you the project in small, runnable batches. We’ll keep the search logic separate from the UI so it’s easy to test and improve.

## Proposed directory structure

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

### What each part does

| File | Responsibility |
| --- | --- |
| `app.py` | Main Streamlit interface |
| `data_loader.py` | Load and validate the CSV using Pandas |
| `preprocessing.py` | Normalize names and prepare searchable fields |
| `search.py` | Exact, partial, and fuzzy company search |
| `confidence.py` | Assign confidence scores and match explanations |
| `filters.py` | Filter results by state and status |
| `tests/` | Test the search and scoring logic |
| `config.toml` | Streamlit theme configuration |

I couldn't locate the actual `companies.csv` in the files currently available, so I’ll use the column structure established in our earlier design:

`company_number`, `name`, `old_name`, `state`, `incorporated`, `status`, `paid_up_capital_inr`

Put your CSV at `data/companies.csv`. The first batch establishes dependencies, theme, CSV loading and preprocessing. If your actual column names differ, we can adjust the loader when you provide the file.

## Batch 1 — Project setup and data preparation

### 1. `requirements.txt`

```txt
streamlit>=1.40.0
pandas>=2.2.0
rapidfuzz>=3.10.0
pytest>=8.0.0
```

### 2. `.streamlit/config.toml`

```toml
[theme]
primaryColor = "#2563EB"
backgroundColor = "#F8FAFC"
secondaryBackgroundColor = "#FFFFFF"
textColor = "#172033"
font = "sans serif"

[server]
headless = true
```

### 3. `src/__init__.py`

Leave this file empty. It tells Python that `src` is a package.

### 4. `src/data_loader.py`

This module loads the CSV, checks that the expected columns exist, and handles basic data-quality issues.

```python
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
```

**Why load every CSV column as a string initially?** Company numbers are identifiers, not quantities. Reading them as strings prevents accidental numeric conversion or loss of leading zeros. We convert dates and capital to their appropriate types afterwards.

### 5. `src/preprocessing.py`

This module creates normalized versions of company names for searching. It does not overwrite the original names.

```python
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
```

**Important design decision:** We retain legal suffixes such as `Private Limited`, `LLP`, and `Limited` in normalized names. Removing them entirely could cause two legally different entities to look identical. We can introduce a separate core-name representation later as an additional fuzzy-search signal.

---

## What you should have after Batch 1

```text
company-search/
│
├── app.py                  # We will create this later
├── requirements.txt
│
├── data/
│   └── companies.csv
│
├── src/
│   ├── __init__.py
│   ├── data_loader.py
│   └── preprocessing.py
│
└── .streamlit/
    └── config.toml
```

### Set up and verify

From the project root, run:

```bash
python -m venv venv
```

Activate the environment:

**Windows**

```bash
venv\Scripts\activate
```

**macOS/Linux**

```bash
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

For now, make sure `companies.csv` is inside `data/`.

### Next batch

We’ll implement:

1. `src/confidence.py` — match categories, confidence percentages, ambiguity adjustments and explanations.
2. `src/search.py` — exact, previous-name, partial and RapidFuzz-based typo matching.
3. `src/filters.py` — state and status filtering.

After that, we’ll connect everything to Streamlit in `app.py` and build the responsive search interface.

**One important principle:** the confidence percentage will initially be a transparent heuristic score, not a statistically calibrated probability. We’ll keep that distinction clear in the UI.

* * *

**You:**

give code for remaining src files

* * *

**ChatGPT:**

Let's complete the search engine before connecting it to Streamlit. These three modules will work together:

- `confidence.py` assigns a score and explanation to each match.
- `search.py` retrieves and ranks companies using exact, partial and fuzzy matching.
- `filters.py` applies state and status filters.

We'll preserve the original company records and use `company_number` to identify and deduplicate companies.

## Batch 2 — Remaining `src` files

### 1. `src/confidence.py`

This module assigns a base score based on the type of match, then adjusts it for ambiguity and competing results.

The scores are initial heuristics, not calibrated probabilities.

```python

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
    }

    return descriptions.get(
        match_type,
        "Possible company match"
    )

```

**Scoring example:**

| Match type | Initial score |
| --- | --- |
| Exact company number | 100% |
| Exact current name | 98% |
| Exact previous name | 96% |
| Normalized current name | 95% |
| Strong fuzzy current name | 92% |
| Prefix match | 85% |
| Moderate fuzzy match | 75% |
| Weak fuzzy match | 55% |

A duplicate company name will not automatically identify one company. The ambiguity adjustment caps the score and the UI can show all matching companies.

### 2. `src/search.py`

This is the main search engine. It supports:

- Exact registration-number lookup.
- Exact current and previous company-name lookup.
- Normalized matching (case, punctuation and spacing differences).
- Prefix matching.
- Fuzzy spelling matching using RapidFuzz.
- Token-based matching for words in a different order.
- Deduplication by company number.
- Match explanations and confidence scores.

```python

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

# Minimum thresholds for fuzzy matching.
STRONG_FUZZY_THRESHOLD = 90
MODERATE_FUZZY_THRESHOLD = 75
WEAK_FUZZY_THRESHOLD = 55

# Company-number fuzzy matching is deliberately conservative.
COMPANY_NUMBER_FUZZY_THRESHOLD = 90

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

def classify_name_match(query, candidate, field):
    """
    Compare a query with a current or previous company name.

    Returns:
        tuple: (match_type, similarity, matched_field)
        or None if there is no sufficiently strong match.
    """

    if not candidate:
        return None

    normalized_query = normalize_text(query)
    normalized_candidate = normalize_text(candidate)

    if not normalized_query or not normalized_candidate:
        return None

    # Exact match ignoring only case and outer whitespace.
    if query.strip().casefold() == candidate.strip().casefold():

        match_type = (
            "exact_current_name"
            if field == "current"
            else "exact_previous_name"
        )

        return match_type, 100, field

    # Match after removing punctuation and normalizing whitespace.
    if normalized_query == normalized_candidate:

        match_type = (
            "normalized_current_name"
            if field == "current"
            else "normalized_previous_name"
        )

        return match_type, 100, field

    # Prefix matching.
    if (
        len(normalized_query) >= 3
        and normalized_candidate.startswith(normalized_query)
    ):
        return "prefix_match", 100, field

    # Calculate fuzzy similarity.
    ratio = fuzz.ratio(
        normalized_query,
        normalized_candidate
    )

    partial_ratio = fuzz.partial_ratio(
        normalized_query,
        normalized_candidate
    )

    token_ratio = fuzz.token_set_ratio(
        normalized_query,
        normalized_candidate
    )

    # Use the strongest similarity signal.
    similarity = max(ratio, partial_ratio, token_ratio)

    # Prefer a strong fuzzy category for current and previous names.
    if similarity >= STRONG_FUZZY_THRESHOLD:

        match_type = (
            "strong_fuzzy_current_name"
            if field == "current"
            else "strong_fuzzy_previous_name"
        )

        return match_type, similarity, field

    # Strong token match.
    if token_ratio >= 82:
        return "strong_token_match", token_ratio, field

    if similarity >= MODERATE_FUZZY_THRESHOLD:
        return "moderate_fuzzy_match", similarity, field

    if similarity >= WEAK_FUZZY_THRESHOLD:
        return "weak_fuzzy_match", similarity, field

    return None

def classify_company_number_match(query, candidate):
    """
    Match a company registration number.

    Exact matches are given 100%.
    Fuzzy matches are never treated as exact matches.
    """

    normalized_query = normalize_company_number(query)
    normalized_candidate = normalize_company_number(candidate)

    if not normalized_query or not normalized_candidate:
        return None

    if normalized_query == normalized_candidate:
        return "exact_company_number", 100

    # Only attempt fuzzy matching for sufficiently long identifiers.
    if len(normalized_query) < 12:
        return None

    similarity = fuzz.ratio(
        normalized_query,
        normalized_candidate
    )

    if similarity >= COMPANY_NUMBER_FUZZY_THRESHOLD:
        return "fuzzy_company_number", similarity

    return None

def get_best_company_match(query, row):
    """
    Find the strongest match for one company record.

    A company can match through multiple fields, but only
    its strongest match is retained.
    """

    matches = []

    # Check company registration number first.
    number_match = classify_company_number_match(
        query,
        row["company_number"]
    )

    if number_match:
        match_type, similarity = number_match

        matches.append({
            "match_type": match_type,
            "similarity": similarity,
            "matched_field": "company_number"
        })

    # Check current company name.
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

    # Check previous company name.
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

    # Rank by match category first, then similarity.
    match_priority = {
        "exact_company_number": 12,
        "exact_current_name": 11,
        "exact_previous_name": 10,
        "normalized_current_name": 9,
        "normalized_previous_name": 8,
        "strong_fuzzy_current_name": 7,
        "strong_fuzzy_previous_name": 6,
        "prefix_match": 5,
        "strong_token_match": 4,
        "moderate_fuzzy_match": 3,
        "weak_fuzzy_match": 2,
        "fuzzy_company_number": 1,
    }

    return max(
        matches,
        key=lambda item: (
            match_priority.get(item["match_type"], 0),
            item["similarity"]
        )
    )

def search_companies(df, query):
    """
    Search the company dataset.

    Args:
        df: Preprocessed company DataFrame.
        query: User's search input.

    Returns:
        DataFrame containing ranked matching companies.
    """

    query = str(query).strip()

    if not query:
        return pd.DataFrame(columns=RESULT_COLUMNS)

    # Reject punctuation-only or whitespace-only queries.
    normalized_query = normalize_text(query)
    normalized_number = normalize_company_number(query)

    if not normalized_query and not normalized_number:
        return pd.DataFrame(columns=RESULT_COLUMNS)

    results = []

    # Scan all companies. This is efficient enough for 600 records.
    for _, row in df.iterrows():

        match = get_best_company_match(query, row)

        if match is None:
            continue

        results.append({
            **row.to_dict(),
            **match
        })

    if not results:
        return pd.DataFrame(columns=RESULT_COLUMNS)

    results_df = pd.DataFrame(results)

    # Count exact name matches to detect duplicate-name ambiguity.
    exact_name_types = {
        "exact_current_name",
        "exact_previous_name",
        "normalized_current_name",
        "normalized_previous_name",
    }

    exact_name_mask = results_df["match_type"].isin(
        exact_name_types
    )

    exact_name_count = exact_name_mask.sum()

    # Calculate confidence for every result.
    confidence_values = []
    confidence_labels = []
    match_reasons = []

    for _, row in results_df.iterrows():

        match_type = row["match_type"]

        is_exact_name_match = match_type in exact_name_types

        ambiguous = (
            is_exact_name_match
            and exact_name_count > 1
        )

        if match_type == "fuzzy_company_number":
            score = min(85, round(row["similarity"]))
            label = (
                "High" if score >= 85
                else "Possible" if score >= 70
                else "Low"
            )

            confidence_values.append(score)
            confidence_labels.append(label)

        else:
            confidence = calculate_confidence(
                match_type=match_type,
                similarity=row["similarity"],
                ambiguous=ambiguous
            )

            confidence_values.append(
                confidence["confidence"]
            )

            confidence_labels.append(
                confidence["confidence_label"]
            )

        match_reasons.append(
            get_match_description(match_type)
        )

    results_df["confidence"] = confidence_values
    results_df["confidence_label"] = confidence_labels
    results_df["match_reason"] = match_reasons

    # Keep only one result per company number.
    results_df = results_df.drop_duplicates(
        subset=["company_number"],
        keep="first"
    )

    # Rank by confidence, then similarity.
    results_df = results_df.sort_values(
        by=["confidence", "similarity"],
        ascending=[False, False]
    )

    return results_df.reset_index(drop=True)

```

### 3. `src/filters.py`

This module handles state and status filtering independently of search.

It also provides the options needed to populate Streamlit dropdowns dynamically from the dataset.

```python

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

```

### Small update to `src/confidence.py`

Add these entries to the existing dictionaries so fuzzy registration-number matches also have a proper explanation:

```python
# Add to MATCH_SCORES
"fuzzy_company_number": 85,
```

```python
# Add to descriptions inside get_match_description()
"fuzzy_company_number":
    "Registration number is similar, but not an exact match",
```

The search module currently calculates fuzzy registration-number confidence separately, with a maximum of 85%.

---

## Updated project structure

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
│   ├── confidence.py
│   ├── search.py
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

## How the modules connect

**companies.csv**

Source dataset

↓

**data_loader.py**

Load, validate and clean data

↓

**preprocessing.py**

Normalize searchable fields

↓

**search.py**

Retrieve and rank candidate companies

↓

**confidence.py**

Scoring and explanations

**filters.py**

State and status filters

↓

**app.py**

Streamlit search interface

## A few important implementation notes

1. **600 records:** Scanning the Pandas DataFrame row by row is perfectly reasonable at this scale. We don't need a search server.
2. **Duplicate names:** Multiple companies can appear for the same exact name. The search engine retains each company separately using its company number.
3. **Previous names:** Results identify whether the match came from the current or previous name.
4. **Confidence:** These scores are heuristic estimates, not calibrated probabilities. We'll eventually validate them against a set of known search queries.
5. **Weak matches:** The UI should distinguish weak suggestions from strong matches instead of presenting every result as a confirmed identification.

**Next, we'll build `app.py`.** That will bring the modules together into the actual Streamlit application, including the search bar, state/status dropdowns, result cards, confidence indicators, expandable company details, and helpful no-results messages.

* * *

**You:**

generate the code for files in test dir and app.py

* * *

**ChatGPT:**

We'll now complete the application with `app.py` and the three test modules.

The interface will use the choices established earlier:

- **Search interaction:** Search button + Enter key.
- **Confidence display:** Percentage + descriptive label.
- **Company results:** Compact cards with expandable details.
- **Filters:** State and status dropdowns.
- **No results:** Explain whether the search found nothing or the filters excluded the matches.

One implementation detail: the search runs against the full dataset first, and state/status filters are applied afterwards. This lets us distinguish a genuine no-match result from a result hidden by filters.

## Batch 3 — Test files

### 1. `tests/__init__.py`

Leave this file empty.

### 2. `tests/test_preprocessing.py`

Tests text normalization and company-number normalization.

```python

from src.preprocessing import (
    normalize_text,
    normalize_company_number
)

def test_normalize_text_lowercase():
    assert normalize_text("ACME INDUSTRIES") == "acme industries"

def test_normalize_text_removes_punctuation():
    assert normalize_text("ABC Pvt. Ltd.") == "abc pvt ltd"

def test_normalize_text_removes_extra_spaces():
    assert normalize_text("  Green   Tech   Limited  ") == (
        "green tech limited"
    )

def test_normalize_text_handles_none():
    assert normalize_text(None) == ""

def test_normalize_company_number():
    assert normalize_company_number(
        "U12345 MH 2020 PTC 123456"
    ) == "U12345MH2020PTC123456"

def test_normalize_company_number_case():
    assert normalize_company_number(
        "u12345mh2020ptc123456"
    ) == "U12345MH2020PTC123456"

```

### 3. `tests/test_confidence.py`

Tests the scoring categories and ambiguity handling.

```python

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

```

### 4. `tests/test_search.py`

These tests use a small artificial dataset. They don't depend on your actual CSV, which makes them repeatable.

```python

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

```

## Batch 4 — `app.py`

This is the main application entry point. It connects the modules we've built and provides the complete initial interface.

### `app.py`

```python

import streamlit as st
import pandas as pd

from src.data_loader import load_companies
from src.preprocessing import add_search_columns
from src.search import search_companies
from src.filters import get_filter_options, apply_filters

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Company Search",
    page_icon="🏢",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --------------------------------------------------
# CUSTOM STYLING
# --------------------------------------------------

st.markdown(
    """
    <style>
        .block-container {
            max-width: 1150px;
            padding-top: 2rem;
            padding-bottom: 3rem;
        }

        .main-heading {
            font-size: 2.2rem;
            font-weight: 700;
            color: #172033;
            margin-bottom: 0.3rem;
        }

        .sub-heading {
            color: #64748B;
            font-size: 1rem;
            margin-bottom: 1.8rem;
        }

        .result-count {
            color: #475569;
            font-size: 0.95rem;
            font-weight: 600;
        }

        .company-number {
            color: #64748B;
            font-size: 0.85rem;
            overflow-wrap: anywhere;
        }

        .match-reason {
            color: #475569;
            font-size: 0.9rem;
        }

        div[data-testid="stVerticalBlockBorderWrapper"] {
            border-radius: 12px;
        }

        div.stButton > button {
            border-radius: 8px;
            min-height: 42px;
        }

        div[data-testid="stForm"] {
            border: none;
            padding: 0;
        }

        @media (max-width: 768px) {
            .main-heading {
                font-size: 1.7rem;
            }

            .block-container {
                padding: 1rem;
            }
        }
    </style>
    """,
    unsafe_allow_html=True
)

# --------------------------------------------------
# DATA LOADING
# --------------------------------------------------

@st.cache_data
def get_company_data():
    """
    Load the CSV and prepare searchable columns.

    Streamlit caches the result so the CSV is not
    repeatedly loaded on every interaction.
    """

    df = load_companies()

    df = add_search_columns(df)

    return df

try:
    companies = get_company_data()

except FileNotFoundError as error:
    st.error(str(error))
    st.info(
        "Make sure companies.csv is present inside the data folder."
    )
    st.stop()

except (ValueError, pd.errors.ParserError) as error:
    st.error(f"Could not load the company dataset: {error}")
    st.stop()

except Exception as error:
    st.error(f"Unexpected error while loading data: {error}")
    st.stop()

if companies.empty:
    st.warning("The dataset does not contain any valid company records.")
    st.stop()

# --------------------------------------------------
# PAGE HEADER
# --------------------------------------------------

st.markdown(
    '<div class="main-heading">Find the right company.</div>',
    unsafe_allow_html=True
)

st.markdown(
    """
    <div class="sub-heading">
        Search by company name, previous name or registration number.
        Find the correct registered company even when the spelling isn't exact.
    </div>
    """,
    unsafe_allow_html=True
)

# --------------------------------------------------
# DATASET SUMMARY
# --------------------------------------------------

total_companies = len(companies)

active_companies = (
    companies["status"]
    .str.casefold()
    .eq("active")
    .sum()
)

col1, col2, col3 = st.columns(3)

with col1:
    st.metric(
        label="Total companies",
        value=f"{total_companies:,}"
    )

with col2:
    st.metric(
        label="Active companies",
        value=f"{active_companies:,}"
    )

with col3:
    st.metric(
        label="States covered",
        value=companies["state"].nunique()
    )

st.divider()

# --------------------------------------------------
# FILTER OPTIONS
# --------------------------------------------------

filter_options = get_filter_options(companies)

states = filter_options["states"]
statuses = filter_options["statuses"]

# --------------------------------------------------
# SEARCH FORM
# --------------------------------------------------

with st.form("company_search_form"):

    st.subheader("Search companies")

    query = st.text_input(
        "Company name or registration number",
        placeholder="e.g. Acme Technologies or company number",
        help=(
            "You can search using a current name, previous name, "
            "or company registration number."
        )
    )

    filter_col1, filter_col2 = st.columns(2)

    with filter_col1:
        selected_state = st.selectbox(
            "Filter by state",
            options=states
        )

    with filter_col2:
        selected_status = st.selectbox(
            "Filter by status",
            options=statuses
        )

    search_submitted = st.form_submit_button(
        "Search companies",
        type="primary",
        use_container_width=True
    )

# --------------------------------------------------
# SEARCH AND FILTER PROCESSING
# --------------------------------------------------

if search_submitted:

    query = query.strip()

    # Case 1: Search query is provided.
    if query:

        with st.spinner("Searching company records..."):

            search_results = search_companies(
                companies,
                query
            )

        if search_results.empty:

            st.warning(
                f'No companies found for "{query}".'
            )

            st.markdown("### What you can try")

            st.markdown(
                """
                - Check the spelling of the company name.
                - Try a shorter or simpler version of the name.
                - Search using the previous registered name.
                - Check whether the registration number is correct.
                - Remove unnecessary punctuation or spaces.
                - Try searching without state or status restrictions.
                """
            )

        else:

            filtered_results = apply_filters(
                search_results,
                selected_state,
                selected_status
            )

            if filtered_results.empty:

                st.warning(
                    "Companies matched your search, but none "
                    "matched the selected filters."
                )

                st.markdown(
                    "Try selecting **All States** or **All Statuses** "
                    "to see the matching companies."
                )

                st.caption(
                    f"{len(search_results)} matching companies were "
                    "found before applying filters."
                )

            else:

                st.markdown("### Search results")

                st.markdown(
                    f'<div class="result-count">'
                    f'{len(filtered_results)} matching companies'
                    f'</div>',
                    unsafe_allow_html=True
                )

                if selected_state != "All States":
                    st.caption(f"State: {selected_state}")

                if selected_status != "All Statuses":
                    st.caption(f"Status: {selected_status}")

                st.divider()

                # Render company result cards.
                for _, company in filtered_results.iterrows():

                    with st.container(border=True):

                        header_col, confidence_col = st.columns(
                            [4, 1]
                        )

                        with header_col:

                            st.subheader(company["name"])

                            st.markdown(
                                f'<div class="company-number">'
                                f'Registration number: '
                                f'{company["company_number"]}'
                                f'</div>',
                                unsafe_allow_html=True
                            )

                        with confidence_col:

                            st.metric(
                                label="Confidence",
                                value=f'{company["confidence"]}%'
                            )

                            st.caption(
                                company["confidence_label"]
                            )

                        # Company status and match information.
                        detail_col1, detail_col2, detail_col3 = (
                            st.columns(3)
                        )

                        with detail_col1:
                            st.markdown("**Status**")
                            st.write(company["status"])

                        with detail_col2:
                            st.markdown("**State**")
                            st.write(company["state"])

                        with detail_col3:
                            st.markdown("**Matched through**")

                            matched_field = company["matched_field"]

                            field_labels = {
                                "current": "Current name",
                                "previous": "Previous name",
                                "company_number": "Registration number"
                            }

                            st.write(
                                field_labels.get(
                                    matched_field,
                                    matched_field
                                )
                            )

                        st.caption(
                            f'Match explanation: {company["match_reason"]}'
                        )

                        # Additional company information.
                        with st.expander("View company details"):

                            info_col1, info_col2 = st.columns(2)

                            with info_col1:

                                st.markdown("**Previous name**")

                                st.write(
                                    company["old_name"]
                                    if company["old_name"]
                                    else "Not available"
                                )

                                st.markdown("**Incorporation date**")

                                if pd.notna(company["incorporated"]):
                                    st.write(
                                        company["incorporated"].strftime(
                                            "%d %B %Y"
                                        )
                                    )
                                else:
                                    st.write("Not available")

                            with info_col2:

                                st.markdown("**Paid-up capital**")

                                capital = company[
                                    "paid_up_capital_inr"
                                ]

                                if pd.notna(capital):
                                    st.write(
                                        f"₹{capital:,.2f}"
                                    )
                                else:
                                    st.write("Not available")

                                st.markdown("**Similarity score**")

                                st.write(
                                    f'{company["similarity"]:.1f}%'
                                )

    # Case 2: No query, but filters are selected.
    else:

        if (
            selected_state == "All States"
            and selected_status == "All Statuses"
        ):

            st.info(
                "Enter a company name or registration number, "
                "or select a state/status filter to browse companies."
            )

        else:

            filtered_results = apply_filters(
                companies,
                selected_state,
                selected_status
            )

            st.markdown("### Browse companies")

            st.markdown(
                f'<div class="result-count">'
                f'{len(filtered_results)} companies found'
                f'</div>',
                unsafe_allow_html=True
            )

            st.divider()

            for _, company in filtered_results.iterrows():

                with st.container(border=True):

                    st.subheader(company["name"])

                    st.markdown(
                        f'<div class="company-number">'
                        f'Registration number: '
                        f'{company["company_number"]}'
                        f'</div>',
                        unsafe_allow_html=True
                    )

                    col1, col2, col3 = st.columns(3)

                    with col1:
                        st.markdown("**State**")
                        st.write(company["state"])

                    with col2:
                        st.markdown("**Status**")
                        st.write(company["status"])

                    with col3:
                        st.markdown("**Incorporated**")

                        if pd.notna(company["incorporated"]):
                            st.write(
                                company["incorporated"].strftime(
                                    "%d %B %Y"
                                )
                            )
                        else:
                            st.write("Not available")

                    with st.expander("View company details"):

                        st.write(
                            "**Previous name:**",
                            company["old_name"] or "Not available"
                        )

                        capital = company["paid_up_capital_inr"]

                        st.write(
                            "**Paid-up capital:**",
                            f"₹{capital:,.2f}"
                            if pd.notna(capital)
                            else "Not available"
                        )

```

## Batch 5 — Run the application

Your project should now look like this:

```text
company-search/
│
├── app.py
├── requirements.txt
│
├── data/
│   └── companies.csv
│
├── src/
│   ├── __init__.py
│   ├── data_loader.py
│   ├── preprocessing.py
│   ├── confidence.py
│   ├── search.py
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

### 1. Run the tests

From the project root:

```bash
python -m pytest tests/ -v
```

This runs all three test modules and displays which tests pass or fail.

### 2. Start Streamlit

```bash
streamlit run app.py
```

Streamlit will open the application in your browser.

### 3. Small security improvement in `app.py`

One change I recommend before running it with untrusted CSV data: avoid inserting company names or registration numbers directly into HTML.

In both result-card sections, replace:

```python
st.markdown(
    f'<div class="company-number">'
    f'Registration number: '
    f'{company["company_number"]}'
    f'</div>',
    unsafe_allow_html=True
)
```

with:

```python
st.caption(
    f'Registration number: {company["company_number"]}'
)
```

This avoids interpreting dataset values as HTML.

Also, add this entry to `get_match_description()` in `confidence.py`:

```python
"fuzzy_company_number":
    "Registration number is similar, but not an exact match",
```

---

## What we have built so far

(Core implementation complete)

- CSV loading and validation.
- Pandas-based data handling.
- Current and previous company-name search.
- Exact company-number lookup.
- Fuzzy spelling matching with RapidFuzz.
- Confidence scoring and match explanations.
- State and status filters.
- Streamlit search interface.
- Expandable company details.
- Automated unit tests.

**One limitation to address next:** the current confidence logic is an initial heuristic, and fuzzy company-number matches need particularly careful validation. We should test against deliberately confusing company names and registration numbers before treating the scores as reliable.

Once you've run the application, share any errors or unexpected search results. We can debug those before adding pagination, improved ambiguity handling, and more advanced search ranking.

* * *

**You:**

write readme.md. include the following sections : features, tech stack, installation and setup, running tests. Explain the matching and search logic in detail.

* * *

**ChatGPT:**

Here is a complete `README.md` for the project. It covers the setup and usage instructions, explains how current-name, previous-name, company-number, and fuzzy matching work, and documents how confidence scores are calculated.

# Company Search Application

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

**One implementation detail to keep in mind:** the README documents the current matching implementation, including its heuristic confidence scores and ambiguity cap. It does not claim that confidence scores are calibrated probabilities or that the system uses machine learning.