# Data provenance

| Item | Value |
|---|---|
| Dataset | Provisional COVID-19 Deaths by Sex and Age |
| Identifier | 9bhg-hcku |
| Publisher | Centers for Disease Control and Prevention (CDC) |
| Provider | National Center for Health Statistics (NCHS), National Vital Statistics System |
| Source page | https://data.cdc.gov/d/9bhg-hcku |
| Catalogue record | https://catalog.data.gov/dataset/provisional-covid-19-death-counts-by-sex-age-and-state |
| First published | 1 May 2020 (catalogue) |
| Data extracted by NCHS ("Data As Of") | 27 September 2023 |
| Updates stopped | 27 September 2023; CDC points to CDC WONDER for later data |
| Catalogue "data last modified" | 21 April 2025 (a metadata date; the file's own `Data As Of` is still 27 Sep 2023) |
| Downloaded for this project | 16 December 2026 |
| Original filename | `Provisional_COVID-19_Deaths_by_Sex_and_Age_20261216.csv` |
| Size | 137,700 rows x 16 columns |
| SHA-256 | `a66437615eddeaa4f078c962b24ad6faf08ea3680f748b02d91db36d39439915` |
| Coverage | Deaths occurring 1 January 2020 to 23 September 2023 |
| Licence | Listed on catalog.data.gov as https://www.usa.gov/government-works (U.S. Government work) |

## Dates are not interchangeable

| Date | Meaning here |
|---|---|
| Date of death | Within `start_date`-`end_date` of each row |
| Reporting period | Month, calendar year, or the whole span (`By Total`) |
| Data As Of | 27 Sep 2023: when NCHS extracted the counts |
| Download date | 16 Dec 2026 |
| Analysis date | Each time `healthcare_analysis.py` runs; it does not change the results |

The data are **historical**. They describe deaths in 2020-2023 and say nothing about current
disease activity.

## Source definitions (CDC/NCHS technical notes)

- COVID-19 deaths: ICD-10 U07.1 reported as a cause that contributed to death (underlying or contributing).
- Pneumonia: J12-J18, excluding deaths that involve influenza (J09-J11).
- Influenza: J09-J11, including deaths that also involve pneumonia or COVID-19.
- Combined: U07.1 or J09-J18.9, each death counted once.
- Counts of 1 to 9 are suppressed under NCHS confidentiality standards.
- Deaths are tabulated by jurisdiction of occurrence, not residence.
- Provisional counts lag final data (CDC gives 1 to 8 weeks or more) and are revised.

Sources: CDC/NCHS technical notes, https://www.cdc.gov/nchs/nvss/vsrr/covid19/tech_notes.htm (archived
27 Sep 2023), and https://www.cdc.gov/nchs/nvss/vsrr/covid_weekly/index.htm.

## Citing the data

National Center for Health Statistics. Provisional COVID-19 Deaths by Sex and Age [dataset]. Centers for
Disease Control and Prevention; 2023 [data as of 27 Sep 2023; accessed 16 Dec 2026]. Available from:
https://data.cdc.gov/d/9bhg-hcku
