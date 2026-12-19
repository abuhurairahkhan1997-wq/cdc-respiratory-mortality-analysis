# Methodology

## Study design

Retrospective, descriptive, ecological analysis of published, aggregated death-certificate counts.
The unit of observation is a count of deaths for one period, jurisdiction, sex and age group.
No individual records are used, and no causal or individual-level inference is made.

## Workflow (`python healthcare_analysis.py`)

| Stage | Module | What it does |
|---|---|---|
| 1 Load | `src/data_loading.py` | Checks the header (missing, unexpected or repeated names), stops on damaged rows, verifies the SHA-256 of the snapshot |
| 2 Explore | `src/data_loading.py` | Shape, types, first and last rows, summaries, category values, period covered |
| 3 Quality | `src/data_quality.py` | Eight checks: missing values, duplicates, types, impossible values, category consistency, outliers, date ranges, completeness |
| 4 Clean | `src/preprocessing.py` | Remove commas and convert to integers that allow missing values; parse dates; flag suppressed counts and partial periods; add proportional mortality. No row is removed |
| Validate | `src/validation.py` | Values unchanged by cleaning; months, sexes, age bands and jurisdictions each add up to the published US total |
| 5 Analyse | `src/analysis.py` | Six questions (below) |
| Sensitivity | `src/sensitivity.py` | Seven exploratory checks of the main conclusions |
| 6 Visualise | `src/visualisation.py` | Eight figures (PNG 300 dpi and SVG), their data as CSV, and captions |

## Rules that prevent double counting

| Dimension | Rule |
|---|---|
| Geography | Either `United States` alone, or the 52 jurisdictions inside it (50 states, DC, New York City). Puerto Rico is analysed as a separate jurisdiction and is never added to the US total. New York and New York City are kept apart |
| Time | One reporting level per question: monthly rows for trends, yearly rows for 2020-2022 comparisons. `By Total` rows are not used in the analyses |
| Sex | `All Sexes` or `Male` + `Female`, never both |
| Age | `All Ages` or the 11 non-overlapping bands, never both; the second, overlapping set (0-17, 18-29, 30-39, 40-49, 50-64) is not used |
| Cause | COVID-19, pneumonia and influenza overlap, so they are never added; the published combined measure counts each death once |
| Partial periods | September 2023 and the year 2023 end on 23 September and are excluded from trends, means and full-year comparisons |

## Measures

- **Counts**: deaths involving a condition (any mention on the certificate).
- **Proportional mortality**: deaths involving COVID-19 as a percentage of all deaths in the same group.
  For pooled periods it is computed from summed counts (sum of numerators / sum of denominators), not by
  averaging percentages. It is not a mortality rate and not an individual risk: the file has no
  population denominators, so no crude, age-specific or age-standardised rate is calculated.
- **Pneumonia involvement**: deaths involving both COVID-19 and pneumonia (excluding influenza) as a
  percentage of deaths involving COVID-19.
- **Changes**: absolute change, relative change, and percentage-point differences for shares.

## Questions

| No. | Question | Data level |
|---|---|---|
| Q1 | How were national monthly deaths distributed? | US, all sexes, all ages, 44 complete months |
| Q2 | How did counts and proportional mortality differ by age and sex? | US, 2020-2022 yearly rows, male and female, 11 bands |
| Q3 | How did monthly deaths change, and when were the peaks? | US, 44 complete months; trailing 12-month mean; change from a year earlier |
| Q4 | Which jurisdictions had the highest and lowest proportional mortality? | 53 jurisdictions, 2020-2022 yearly rows, pooled |
| Q5 | Did monthly COVID-19 and influenza deaths move together? | US, 44 months; Pearson and Spearman, overall, from April 2020, within each year, and on month-to-month changes |
| Q6 | How often did pneumonia accompany COVID-19, by age and year? | US, 2020-2022 yearly rows, 11 bands and all ages |

## Statistical choices

- Mean, median, standard deviation, quartiles, interquartile range and skewness are reported together;
  the median and IQR are preferred because monthly counts are strongly right-skewed.
- Outliers are identified with the 1.5 x IQR rule within each jurisdiction (z-scores assume a roughly
  normal shape, which these shares do not have). Outliers are retained: they coincide across many
  jurisdictions in the same months, as real epidemic waves do.
- The 12-month trailing mean spans exactly one yearly cycle, so it removes most seasonal variation
  without looking ahead. It starts in December 2020, the first month with 12 months of history.
- Correlations are descriptive. Months are serially dependent and share seasonality, so no p-values or
  confidence intervals are reported, and correlation is not interpreted as causation.
- No forecasting or machine learning is used: neither is needed for the questions.

## Sensitivity analyses (exploratory)

| Check | Question |
|---|---|
| S1 | Do yearly and monthly rows give the same 2020-2022 share, and how do partial periods change monthly statistics? |
| S2 | Do the 52 jurisdictions add up to the published US total for every measure and year? |
| S3 | How many jurisdiction-years and jurisdiction-months are suppressed? |
| S4 | Does the ranking change if monthly percentages are averaged instead of pooled? |
| S5 | Does ranking by deaths differ from ranking by proportional mortality? |
| S6 | Is the jurisdiction ranking stable from year to year? |
| S7 | Does the age pattern of proportional mortality change between years? |

The summary of whether each conclusion holds is written to `results/tables/sensitivity_summary.csv`.
