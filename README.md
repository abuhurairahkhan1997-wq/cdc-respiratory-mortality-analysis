# Respiratory Mortality in the United States, 2020–2023

A reproducible Python analysis of 137,700 aggregated CDC death-certificate counts for COVID-19,
pneumonia and influenza, by month, age, sex and jurisdiction. Every figure traces back to checked
data, every death is counted once, and suppressed counts are never filled in.

**Study type:** retrospective descriptive ecological analysis of public, aggregated data ·
**Language:** Python (pandas, NumPy, Matplotlib, seaborn) · **Report:** [docs/scientific_report.pdf](docs/scientific_report.pdf)

## Overview

The CDC/NCHS file *Provisional COVID-19 Deaths by Sex and Age* is easy to misuse. It holds national
totals beside the states inside them, yearly totals beside months, two overlapping sets of age groups,
causes of death that overlap, and blanks that hide small counts. Adding rows without care counts the
same deaths several times. This project shows how to work with such data responsibly: check it,
choose one non-overlapping level for each question, reconcile the parts with the published totals,
and test whether the conclusions survive other reasonable choices.

## Key findings

All figures are calculated by the code from the data; none is typed in.

| Finding | Evidence |
|---|---|
| COVID-19 was involved in **1,095,090** US deaths in 2020–2022, **10.8%** of all 10,150,748 deaths | Q2, S1 |
| Deaths came in four waves, peaking in April 2020, **January 2021 (105,565 deaths, 28.3% of all deaths that month)**, September 2021 and January 2022; the 12-month average fell from 46,322 to 7,839 a month by August 2023 | Q3, Figure 1 |
| People aged 65 and over accounted for **75.2%** of COVID-19 deaths, yet in 2021 COVID-19's share of deaths peaked at ages 45–54 (18.2%) | Q2, S7, Figure 7 |
| Proportional mortality, 2020–2022 pooled, ranged from **18.0% in New York City to 4.3% in Vermont**, but jurisdiction rankings changed markedly between years (rank correlation 0.12–0.54) | Q4, S6, Figure 3 |
| Pneumonia (excluding influenza) was recorded in **46.7%, 56.0% and 44.8%** of COVID-19 deaths in 2020, 2021 and 2022: **11.2 percentage points** lower in 2022 than 2021, and lower in every age group from 15 years | Q6, Figure 8 |
| Monthly COVID-19 and influenza deaths had **no consistent relationship** (Spearman −0.24 overall; −0.17 to +0.93 within single years) | Q5, Figure 6 |

## Featured visualisation

![Monthly deaths involving COVID-19 in the United States with a 12-month average](results/figures/fig01_covid_deaths_monthly_trend.png)

*Monthly deaths involving COVID-19, United States, January 2020 to August 2023, with the trailing
12-month mean. Recent months are provisional.*

## Research questions

1. How were national monthly deaths involving COVID-19, pneumonia and influenza distributed?
2. How did counts and proportional mortality differ by age group and sex?
3. How did monthly deaths change over time, and when were the waves?
4. How much did proportional mortality vary between jurisdictions, and how stable was the ranking?
5. Did monthly COVID-19 and influenza deaths move together?
6. How often did pneumonia accompany COVID-19, and did that change by age and year?

## Dataset

| Item | Value |
|---|---|
| Source | CDC / National Center for Health Statistics, [Provisional COVID-19 Deaths by Sex and Age](https://data.cdc.gov/d/9bhg-hcku) (`9bhg-hcku`) |
| Snapshot | 137,700 rows x 16 columns, data as of 27 Sep 2023 (no longer updated), downloaded 16 Dec 2026 |
| Coverage | Deaths 1 Jan 2020 – 23 Sep 2023; United States, 50 states, DC, New York City, Puerto Rico |
| Measures | Deaths involving COVID-19 (U07.1), pneumonia (J12–J18, excluding influenza), influenza (J09–J11), any of the three, and all causes |
| Licence | U.S. Government work; included in [`data/raw/`](data/raw) with attribution |

Details: [data provenance](docs/data_provenance.md) · [data dictionary](docs/data_dictionary.md) · [data folder](data/README.md)

## Methodology

```
data/raw (read-only, SHA-256 checked)
  -> 1 load and validate schema -> 2 explore -> 3 eight quality checks
  -> 4 clean (no rows removed) -> validate and reconcile with published totals
  -> 5 six questions -> sensitivity analyses -> 6 figures, tables and captions
```

Each question uses exactly one level of geography, period, sex and age. Proportional mortality for a
period is computed from summed counts, not by averaging percentages. Full details:
[docs/methodology.md](docs/methodology.md).

## Data quality and validation

| Check | Result |
|---|---|
| Suppressed counts (1–9) | 97,896 rows (71.1%) have at least one hidden count; every one carries CDC's footnote. Kept missing and flagged, never set to zero |
| Duplicates | None (exact or by the six-column key, after tidying labels) |
| Impossible values | None (negative counts, parts larger than wholes, invalid dates) |
| Completeness | 50 periods x 54 jurisdictions x 3 sexes x 17 age groups = 137,700 rows, all present |
| Partial periods | September 2023 and the year 2023 end on 23 September; flagged and excluded from trends |
| Reconciliation | For 2020–2022, months, sexes, the 11 age bands and the 52 jurisdictions each add up exactly to the published US totals for COVID-19 and all-cause deaths |

Outputs: [`results/quality_control/`](results/quality_control).

## Results

| | |
|---|---|
| ![COVID-19 share of deaths by age and sex](results/figures/fig02_covid_share_by_age_sex.png) | ![Highest and lowest jurisdictions by COVID-19 share of deaths](results/figures/fig03_covid_share_jurisdiction_ranking.png) |
| Proportional mortality by age and sex, 2020–2022 | Ten highest and ten lowest jurisdictions, 2020–2022 pooled |
| ![COVID-19 share of deaths by age group and quarter](results/figures/fig07_covid_share_age_by_quarter.png) | ![Pneumonia among COVID-19 deaths by age and year](results/figures/fig08_pneumonia_share_of_covid_deaths.png) |
| Proportional mortality by age and quarter | Pneumonia among COVID-19 deaths, by age and year |

All eight figures (PNG 300 dpi and SVG), with captions: [`results/figures/captions.md`](results/figures/captions.md).
The numbers behind each figure, and every analytical table: [`results/tables/`](results/tables).

## Sensitivity analysis

| Check | Result | Conclusion |
|---|---|---|
| Yearly vs monthly rows for 2020–2022 | 10.79% both ways | unchanged |
| Pooled vs averaged monthly percentages (ranking) | rank correlation 0.95; 8 of 10 top places shared | unchanged |
| Ranking in each separate year | New York City ranked 1st, 16th and 3rd; Vermont 53rd, 53rd and 51st | extremes broadly hold; the middle of the ranking does not |
| Correlation from April 2020 instead of January 2020 | Spearman −0.10 instead of −0.24 | still weak |
| Correlation of month-to-month changes | Spearman +0.37 | sign reverses: no stable relationship |
| Peak age band of proportional mortality by year | 75–84 (2020), 45–54 (2021), 75–84 (2022) | age pattern shifted in 2021 |
| Published totals vs sum of jurisdictions, six measures | 17 of 18 year-measure pairs exact; influenza 2021 short by 100 because of 21 hidden counts | suppression documented, not filled |

Full output: [`results/tables/sensitivity_summary.csv`](results/tables/sensitivity_summary.csv).

## Technology stack

Python 3.11–3.13 · pandas · NumPy · Matplotlib · seaborn · pytest · Ruff · GitHub Actions

## Repository structure

```
healthcare_analysis.py      one-command entry point
src/                        config, loading, quality, preprocessing, validation,
                            analysis, sensitivity, visualisation, reporting
data/raw/                   CDC snapshot (read-only)
data/processed/             cleaned file, regenerated by the run
results/figures/            8 figures (PNG + SVG) and captions
results/tables/             analytical, sensitivity and figure-data tables (CSV)
results/quality_control/    quality checks, cleaning log, validation
docs/                       report, methodology, provenance, dictionary, limitations, reproducibility,
                            validation report
tests/                      32 automated tests
```

## Installation

```bash
git clone https://github.com/abuhurairahkhan1997-wq/cdc-respiratory-mortality-analysis.git
cd cdc-respiratory-mortality-analysis
python -m venv .venv
```

Activate the environment: `.venv\Scripts\activate` on Windows, or `source .venv/bin/activate` on macOS and Linux. Then run:

```bash
python -m pip install -r requirements.txt
```

## Reproducing the analysis

The data are already in `data/raw/`. Run:

```bash
python healthcare_analysis.py
```

This writes `data/processed/healthcare_cleaned.csv` and everything in `results/`, and prints a
stage-by-stage report. The run stops if the raw file's checksum differs from the verified snapshot.

## Testing

```bash
python -m pip install -r requirements-dev.txt
ruff check .
python -m pytest
```

Tested environments are listed in [docs/reproducibility.md](docs/reproducibility.md). The GitHub
Actions workflow (lint, tests and full pipeline) [passed on commit `c7c5fbc`](https://github.com/abuhurairahkhan1997-wq/cdc-respiratory-mortality-analysis/actions/runs/50548925759)
on 19 December 2026, on Ubuntu and Windows with Python 3.11, 3.12 and 3.13. The latest checks are in the
[validation report](docs/validation_report.md).

## Limitations

The data are aggregated, provisional and frozen in September 2023; they contain no population
denominators, so shares of deaths are not mortality rates or individual risks. Deaths are counted
where they occurred, certificates are coded differently across places and time, and suppression
affects small groups. See [docs/limitations.md](docs/limitations.md).

## Scientific report

[docs/scientific_report.pdf](docs/scientific_report.pdf): structured abstract, methods, results,
sensitivity analyses, discussion and limitations. Not peer reviewed.

## Data and code availability

The CDC data are a U.S. Government work, redistributed here unchanged with attribution; the original is
at https://data.cdc.gov/d/9bhg-hcku. Code is released under the MIT licence. Figures and documentation
may be reused with attribution to the author.

## Citation

See [CITATION.cff](CITATION.cff). Please also cite the dataset as given in
[docs/data_provenance.md](docs/data_provenance.md).

## Author

**Pathan Abu Hurairah Rahman**
MSc Bioinformatics, University of Liverpool · MSc Medical Biotechnology, Sarvajanik University

The code, checks and documentation were developed with help from an AI assistant (Claude, Anthropic).
The author directed the work, ran the analysis, reviewed the outputs and is responsible for the content.

## Licence and acknowledgements

Code: [MIT](LICENSE). Data: National Center for Health Statistics, Centers for Disease Control and
Prevention. This project is independent and is not endorsed by CDC or NCHS.
