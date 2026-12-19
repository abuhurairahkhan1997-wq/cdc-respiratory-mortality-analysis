# Data

## `raw/` - the source file (read-only)

`Provisional_COVID-19_Deaths_by_Sex_and_Age_20261216.csv` is the CDC/NCHS dataset
*Provisional COVID-19 Deaths by Sex and Age* (identifier `9bhg-hcku`), downloaded on
16 December 2026. CDC stopped updating it on 27 September 2023, so the file is a fixed
historical snapshot. The analysis only reads it.

| Property | Value |
|---|---|
| Rows x columns | 137,700 x 16 |
| SHA-256 | `a66437615eddeaa4f078c962b24ad6faf08ea3680f748b02d91db36d39439915` |
| Source page | https://data.cdc.gov/d/9bhg-hcku |
| Direct CSV | https://data.cdc.gov/api/views/9bhg-hcku/rows.csv?accessType=DOWNLOAD |
| Licence | U.S. Government work (catalog.data.gov lists https://www.usa.gov/government-works) |

The run stops if the checksum differs, so a re-published file cannot silently replace this
snapshot. To analyse a newer download on purpose, save it under a new name in this folder and run
`python healthcare_analysis.py --data data/raw/<new file> --allow-new-snapshot`.

To check the file yourself on Windows: `certutil -hashfile data\raw\<file> SHA256`;
on macOS or Linux: `shasum -a 256 data/raw/<file>`.

## `processed/` - created by the analysis

`healthcare_cleaned.csv` (137,700 x 19) is written by `python healthcare_analysis.py`. It is not
committed because it is regenerated in seconds. Its columns are described in
[`docs/data_dictionary.md`](../docs/data_dictionary.md).
