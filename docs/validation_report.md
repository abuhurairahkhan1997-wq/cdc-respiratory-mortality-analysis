# Validation report

**Date:** 27 December 2026
**Checked by:** Claude (AI assistant), at the author's request
**Checked:** commit `c7c5fbc`, plus the documentation changes listed below

## Results

| Check | Result |
|---|---|
| Raw CDC file SHA-256 | Passed: `a66437615eddeaa4f078c962b24ad6faf08ea3680f748b02d91db36d39439915`, bytes unchanged |
| Lint (`ruff check .`) | Passed on Python 3.11, 3.12 and 3.13 |
| Tests (`python -m pytest`) | 32 passed on each version |
| Full pipeline (`python healthcare_analysis.py`) | Finished without errors on each version |
| 24 result tables from each run against the committed tables | Identical |
| 8 figures | Regenerated; not identical images (see below) |
| GitHub Actions, commit `c7c5fbc` | Passed on GitHub on 19 December 2026: 6 jobs, Ubuntu and Windows, Python 3.11 to 3.13 |
| Relative links in the documentation | Passed |
| `CITATION.cff` format | Passed |
| CDC dataset page | Opened. It confirms updates stopped on 27 September 2023 and lists the data as U.S. Government public domain |

Local runs used Linux with pandas 3.1.2, Matplotlib 3.11.2 and seaborn 0.13.2, and NumPy 2.4.6 (Python 3.11) or
2.5.5 (Python 3.12 and 3.13).

**Figures.** The committed figures use a different font from the one on the test machine, so the images are not
identical. The numbers behind all eight match exactly. Figures 1 and 3 were also compared by eye and differ only in
font and spacing. The original figures were kept.

**One failed attempt.** The first pipeline run stopped with `No module named 'src'`. The cause was a Python setting
(`PYTHONSAFEPATH=1`) on the test machine, not the project. Without that setting, the unchanged code ran normally.

## Headline numbers recalculated from the raw file

A separate short script, which did not use the project's code, gave the same results as the README.

| Result | Value |
|---|---:|
| Rows and columns | 137,700 x 16 |
| COVID-19 deaths, US, 2020-2022 | 1,095,090 |
| Share of all 10,150,748 deaths | 10.8% |
| January 2021 peak | 105,565 deaths, 28.3% of that month's deaths |
| COVID-19 deaths at age 65 and over | 75.2% |
| Highest and lowest shares | New York City 18.0%, Vermont 4.3% |
| Pneumonia among COVID-19 deaths, 2020, 2021, 2022 | 46.7%, 56.0%, 44.8% |
| Rows with a suppressed count | 97,896 (71.1%), all with CDC's footnote |

## Interpretation checked and preserved

- The data are historical and provisional, frozen on 27 September 2023.
- Suppressed counts (1 to 9) stay missing. They are never set to zero or estimated.
- Shares are proportional mortality: a percentage of deaths, not a death rate or a person's risk.

## Changes made

| File | Change |
|---|---|
| `README.md` | Real repository address; clearer activation step; verified GitHub Actions status; link to this report |
| `docs/reproducibility.md` | GitHub Actions result; note that fonts can change figure images |
| `CITATION.cff` | Repository address added |
| `CHANGELOG.md` | Entry for this update |
| `docs/validation_report.md` | New |

Code, tests, raw data, tables, figures and the scientific report are unchanged.

## Not tested

- Windows was not tested directly in this review. The evidence for Windows is the GitHub Actions run above.
- macOS.
- The other CDC, data.gov and usa.gov links were not opened.
- The GitHub Actions logs, which need a sign-in. The status and the list of jobs are public.
- The new commit. GitHub Actions will run again after it is pushed.

## Note on the scientific report

Page 10 of the PDF says GitHub Actions "had not been run at the time of writing". That was true when the report was
made, so the PDF was left as it is.
