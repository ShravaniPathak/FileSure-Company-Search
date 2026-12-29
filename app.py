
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
                - Ensure that your search is minimum 3 characters long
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
                                f'Registration number: {company["company_number"]}'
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

