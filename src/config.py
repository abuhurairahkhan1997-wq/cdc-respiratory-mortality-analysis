"""Paths, dataset constants and the shared visual style.

Everything that describes the source file lives here, so that the analysis
modules contain no hidden assumptions about it. No analytical result is stored
in this module: every number in the outputs is calculated from the data.
"""

from pathlib import Path

# -----------------------------------------------------------------------------
# Paths (all relative to the repository root, so the project runs anywhere)
# -----------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
RESULTS_DIR = ROOT / "results"
FIGURES_DIR = RESULTS_DIR / "figures"
TABLES_DIR = RESULTS_DIR / "tables"
QC_DIR = RESULTS_DIR / "quality_control"

RAW_FILENAME = "Provisional_COVID-19_Deaths_by_Sex_and_Age_20261216.csv"
DATA_FILE = RAW_DIR / RAW_FILENAME
CLEAN_FILE = PROCESSED_DIR / "healthcare_cleaned.csv"

# SHA-256 of the snapshot downloaded on 16 December 2026. The run stops if the
# file differs, so that a re-published dataset cannot silently replace it.
EXPECTED_SHA256 = "a66437615eddeaa4f078c962b24ad6faf08ea3680f748b02d91db36d39439915"

SOURCE_URL = "https://data.cdc.gov/d/9bhg-hcku"
DOWNLOAD_URL = "https://data.cdc.gov/api/views/9bhg-hcku/rows.csv?accessType=DOWNLOAD"

# -----------------------------------------------------------------------------
# Columns: the 16 published names and the short names used after cleaning
# -----------------------------------------------------------------------------
COLUMN_NAMES = {
    "Data As Of": "data_as_of",
    "Start Date": "start_date",
    "End Date": "end_date",
    "Group": "group",
    "Year": "year",
    "Month": "month",
    "State": "state",
    "Sex": "sex",
    "Age Group": "age_group",
    "COVID-19 Deaths": "covid_deaths",
    "Total Deaths": "total_deaths",
    "Pneumonia Deaths": "pneumonia_deaths",
    "Pneumonia and COVID-19 Deaths": "pneumonia_covid_deaths",
    "Influenza Deaths": "influenza_deaths",
    "Pneumonia, Influenza, or COVID-19 Deaths": "combined_deaths",
    "Footnote": "footnote",
}
RAW_MEASURES = list(COLUMN_NAMES)[9:15]          # the six death counts, as published
MEASURES = [COLUMN_NAMES[name] for name in RAW_MEASURES]
DATE_COLUMNS = ["Data As Of", "Start Date", "End Date"]
KEY_COLUMNS = ["Group", "Year", "Month", "State", "Sex", "Age Group"]

# The file holds two overlapping sets of age groups. These eleven do not
# overlap and together make up "All Ages"; the others are never added to them.
AGE_BANDS = [
    "Under 1 year", "1-4 years", "5-14 years", "15-24 years", "25-34 years",
    "35-44 years", "45-54 years", "55-64 years", "65-74 years", "75-84 years",
    "85 years and over",
]
OTHER_AGE_LABELS = [
    "All Ages", "0-17 years", "18-29 years", "30-39 years", "40-49 years",
    "50-64 years",
]
SEX_LABELS = ["All Sexes", "Female", "Male"]
GROUP_LABELS = ["By Month", "By Total", "By Year"]

# The national total covers the 50 states, DC and New York City (New York
# excludes New York City). Puerto Rico is published but is not in that total.
NATIONAL = "United States"
OUTSIDE_US_TOTAL = "Puerto Rico"

FULL_YEARS = [2020, 2021, 2022]  # 2023 stops on 23 September, so it is not comparable.
MIN_BASE_FOR_PCT = 1_000         # no percentage change is shown from a smaller base
MIN_DEATHS_FOR_STABLE_PCT = 100  # shares resting on fewer deaths are flagged as unstable
ROLLING_WINDOW = 12              # months: one full yearly cycle

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

# -----------------------------------------------------------------------------
# Visual style: navy, teal, vermilion and grey on white. Every year also has
# its own marker and line style, so no chart relies on colour alone.
# -----------------------------------------------------------------------------
NAVY, TEAL, VERMILION, GREY = "#1F3A5F", "#2A8C8C", "#D55E00", "#6B6B6B"
LIGHT_NAVY, LIGHT_TEAL = "#7F9CC0", "#B3DAD7"
YEAR_STYLE = {
    2020: (NAVY, "o", "-"), 2021: (VERMILION, "s", "--"),
    2022: (TEAL, "^", "-."), 2023: (GREY, "D", ":"),
}
SOURCE = "Source: CDC/NCHS, Provisional COVID-19 Deaths by Sex and Age (9bhg-hcku), data as of 27 Sep 2023."
FIGURE_DPI = 300
