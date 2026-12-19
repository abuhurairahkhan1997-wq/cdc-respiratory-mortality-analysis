# Data dictionary

Definitions follow the CDC/NCHS technical notes for provisional COVID-19 death counts. Every count
is a number of deaths in one period, jurisdiction, sex and age group; a row is never a person.

| Cleaned column | Raw column | Meaning |
|---|---|---|
| `data_as_of` | Data As Of | Date NCHS extracted the data (27 Sep 2023 for every row) |
| `start_date`, `end_date` | Start Date, End Date | First and last day of the reporting period (date of death) |
| `group` | Group | Reporting level: `By Month`, `By Year` or `By Total` (Jan 2020 to 23 Sep 2023) |
| `year`, `month` | Year, Month | Blank by design for `By Total` (year) and for `By Year`/`By Total` (month) |
| `state` | State | Jurisdiction **of occurrence**: `United States`, 50 states, DC, `New York City`, `Puerto Rico`. `New York` excludes New York City. The US total covers the 50 states, DC and New York City, not Puerto Rico |
| `sex` | Sex | `All Sexes`, `Female`, `Male` |
| `age_group` | Age Group | 17 labels in two overlapping sets; the analysis uses the 11 non-overlapping bands from `Under 1 year` to `85 years and over`, or `All Ages`, never both |
| `covid_deaths` | COVID-19 Deaths | Deaths with COVID-19 (ICD-10 U07.1) recorded as an underlying or contributing cause |
| `total_deaths` | Total Deaths | Deaths from all causes |
| `pneumonia_deaths` | Pneumonia Deaths | Deaths involving pneumonia (J12.0-J18.9), **excluding** deaths that also involved influenza; includes deaths that also involved COVID-19 |
| `pneumonia_covid_deaths` | Pneumonia and COVID-19 Deaths | Deaths involving both COVID-19 and pneumonia (excluding influenza) |
| `influenza_deaths` | Influenza Deaths | Deaths involving influenza (J09-J11), including those that also involved pneumonia or COVID-19 |
| `combined_deaths` | Pneumonia, Influenza, or COVID-19 Deaths | Deaths involving any of the three (U07.1 or J09-J18.9), each death counted once |
| `footnote` | Footnote | CDC's note that counts of 1 to 9 are suppressed |
| `has_suppressed_count` | (added) | True if any count in the row is suppressed |
| `is_partial_period` | (added) | True for September 2023 and for the year 2023, which end on 23 September |
| `covid_share_pct` | (added) | Proportional mortality: `covid_deaths / total_deaths x 100`; missing if either count is suppressed or the denominator is 0 |

## Missing values: four different meanings

| Kind | Where | Treatment |
|---|---|---|
| Confirmed zero | a published `0` | kept as 0 |
| Suppressed count (1-9) | blank cell with the CDC footnote | kept missing and flagged; never set to zero or estimated |
| Structurally inapplicable | `year` for `By Total`, `month` for yearly and total rows | kept missing |
| Unexplained missing | none found | - |
