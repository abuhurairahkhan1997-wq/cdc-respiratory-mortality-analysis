"""Stage 6: eight figures, each saved as a 300 dpi PNG and an SVG, with the plotted numbers
saved as a CSV table.
"""

import textwrap
from dataclasses import dataclass
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.ticker import FuncFormatter, LogLocator, NullFormatter

from src.analysis import female_higher_when_young, largest_cell
from src.config import (
    AGE_BANDS,
    FIGURE_DPI,
    FIGURES_DIR,
    FULL_YEARS,
    GREY,
    LIGHT_NAVY,
    LIGHT_TEAL,
    NATIONAL,
    NAVY,
    SOURCE,
    TABLES_DIR,
    VERMILION,
    YEAR_STYLE,
)
from src.reporting import month_label, print_title


@dataclass
class ChartWriter:
    """Saves each figure as PNG and SVG, and the numbers it shows as a CSV table."""

    figures_dir: Path
    tables_dir: Path

    def save(self, figure: plt.Figure, stem: str, note: str, data: pd.DataFrame) -> None:
        """Add the source line, write PNG, SVG and CSV, close the figure and report it."""
        figure.text(0.01, 0.005, textwrap.fill(f"{SOURCE} {note}", width=125),
                    fontsize=9.5, color=GREY, va="bottom")
        figure.tight_layout(rect=(0, 0.07, 1, 1))
        figure.savefig(self.figures_dir / f"{stem}.png", dpi=FIGURE_DPI)
        # A fixed hash salt and no date keep the SVG identical from run to run.
        figure.savefig(self.figures_dir / f"{stem}.svg", metadata={"Date": None})
        plt.close(figure)
        data.to_csv(self.tables_dir / f"{stem}_data.csv", float_format="%.4f", lineterminator="\n")
        print(f"Saved: figures/{stem}.png, .svg and tables/{stem}_data.csv")


def visualise(df_clean: pd.DataFrame, results: dict,
              figures_dir: Path = FIGURES_DIR, tables_dir: Path = TABLES_DIR) -> None:
    """Draw the eight figures from the Stage 5 results.

    Each figure is written as a 300 dpi PNG and an SVG, and the plotted numbers as a CSV.
    """
    print_title("STAGE 6 - DATA VISUALISATION")
    for folder in (figures_dir, tables_dir):
        folder.mkdir(parents=True, exist_ok=True)
    writer = ChartWriter(figures_dir, tables_dir)
    sns.set_theme(style="ticks", rc={
        "font.size": 12, "axes.titlesize": 14, "axes.labelsize": 12, "xtick.labelsize": 11,
        "ytick.labelsize": 11, "legend.fontsize": 11, "axes.titlelocation": "left",
        "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
        "svg.hashsalt": "cdc-respiratory-mortality", "axes.edgecolor": "#333333",
    })
    plot_monthly_trend(results["trend"], writer)
    plot_age_sex(results["age_sex_share"], writer)
    plot_ranking(results["ranking"], results["national_share"], writer)
    plot_distribution(results["trend"], writer)
    plot_spread_by_year(df_clean, writer)
    plot_covid_influenza(results["monthly"], results["correlation"], writer)
    plot_age_heatmap(df_clean, writer)
    plot_pneumonia_share(results["pneumonia_share"], writer)
    saved = sorted(figures_dir.glob("*.png"))
    print(f"\nAll figures saved: {len(saved)} PNG and {len(saved)} SVG files in results/figures/")


def set_title(ax: plt.Axes, text: str, width: int = 72) -> None:
    """Set a left-aligned title, wrapped so that it never runs off the chart."""
    ax.set_title(textwrap.fill(text, width=width), pad=12)


def thousands(value: float, _position: int) -> str:
    """Format an axis value with thousands commas."""
    return f"{value:,.0f}"


def plot_monthly_trend(trend: pd.DataFrame, writer: ChartWriter) -> None:
    """Chart 1 (line): national monthly COVID-19 deaths."""
    peak = trend.loc[trend["covid_deaths"].idxmax()]
    last = trend.iloc[-1]
    figure, ax = plt.subplots(figsize=(10, 5.6))
    # The monthly line stays visible, so the smooth line cannot make the trend look too certain.
    ax.plot(trend["start_date"], trend["covid_deaths"], color=LIGHT_NAVY, linewidth=1.5,
            marker="o", markersize=4, label="Deaths in the month")
    ax.plot(trend["start_date"], trend["average_12_months"], color=NAVY, linewidth=3,
            label="Average of the last 12 months")
    ax.legend(loc="upper right")
    ax.annotate(f"{peak['label']}: {peak['covid_deaths']:,.0f}",
                xy=(peak["start_date"], peak["covid_deaths"]),
                xytext=(12, -2), textcoords="offset points", va="center")
    set_title(ax, f"US COVID-19 deaths peaked in {peak['label']} and were "
                  f"{1 - last['covid_deaths'] / peak['covid_deaths']:.0%} lower by {last['label']}")
    ax.set_xlabel("Month of death")
    ax.set_ylabel("COVID-19 deaths per month")
    ax.set_ylim(0, peak["covid_deaths"] * 1.08)
    ax.yaxis.set_major_formatter(FuncFormatter(thousands))
    ticks = trend.loc[trend["month"].isin([1, 4, 7, 10])]
    ax.set_xticks(ticks["start_date"], ticks["label"], rotation=45, ha="right")
    writer.save(figure, "fig01_covid_deaths_monthly_trend",
                "September 2023 is left out (incomplete); recent months are provisional.",
                trend[["start_date", "label", "covid_deaths", "average_12_months"]])


def plot_age_sex(share: pd.DataFrame, writer: ChartWriter) -> None:
    """Chart 2 (grouped horizontal bar): COVID-19 share of deaths by age and sex."""
    ages = share.index[::-1]
    positions = np.arange(len(ages))
    top_age, top_sex = largest_cell(share)
    if not female_higher_when_young(share):
        raise ValueError("The title of Chart 2 no longer matches the data.")
    figure, ax = plt.subplots(figsize=(10, 7))
    ax.barh(positions + 0.2, share.loc[ages, "Male"], height=0.38, color=NAVY, label="Male")
    ax.barh(positions - 0.2, share.loc[ages, "Female"], height=0.38, color=VERMILION, label="Female",
            hatch="//", edgecolor="white", linewidth=0)
    set_title(ax, f"COVID-19's share of deaths was largest in {top_sex.lower()}s aged {top_age}, but from "
                  "age 1 to 44 it was higher in females")
    ax.set_xlabel("Deaths involving COVID-19, % of all deaths, 2020-2022")
    ax.set_ylabel("Age group")
    ax.set_yticks(positions, ages)
    ax.legend(loc="upper right")
    writer.save(figure, "fig02_covid_share_by_age_sex",
                "United States. Proportional mortality, not a risk of dying.", share)


def plot_ranking(ranking: pd.DataFrame, national_share: float, writer: ChartWriter) -> None:
    """Chart 3 (ranking bars): ten highest and ten lowest jurisdictions."""
    figure, axes = plt.subplots(2, 1, figsize=(10, 8.4), sharex=True)
    for ax, rows, colour, heading in [
        (axes[0], ranking.head(10), NAVY, "Ten highest"), (axes[1], ranking.tail(10), GREY, "Ten lowest")]:
        rows = rows.iloc[::-1]
        bars = ax.barh(rows["state"], rows["covid_share_pct"], color=colour, height=0.72)
        ax.bar_label(bars, fmt="%.1f", padding=4, fontsize=11)
        ax.axvline(national_share, color="black", linestyle="--", linewidth=1.2)
        ax.text(0.99, 0.04, heading, transform=ax.transAxes, ha="right", color=GREY)
        ax.set_ylabel("Jurisdiction")
    axes[0].text(national_share + 0.1, 9.75, f"United States {national_share:.1f}%", va="bottom", fontsize=11)
    axes[0].set_ylim(-0.6, 10.5)
    first, last = ranking.iloc[0], ranking.iloc[-1]
    set_title(axes[0], f"COVID-19 was involved in {first['covid_share_pct']:.1f}% of deaths in "
                       f"{first['state']} but only {last['covid_share_pct']:.1f}% in {last['state']}")
    axes[1].set_xlabel("Deaths involving COVID-19, % of all deaths, 2020-2022")
    axes[1].set_xlim(0, first["covid_share_pct"] * 1.12)
    axes[1].set_xticks(np.arange(0, axes[1].get_xlim()[1], 2))
    writer.save(figure, "fig03_covid_share_jurisdiction_ranking",
                "Jurisdiction of occurrence. New York excludes New York City. Not a measure of care.",
                ranking.assign(us_share_pct=national_share))


def plot_distribution(trend: pd.DataFrame, writer: ChartWriter) -> None:
    """Chart 4 (histogram): how often each level of monthly deaths occurred."""
    deaths = trend["covid_deaths"]
    top = int(np.ceil(deaths.max() / 10_000) * 10_000)
    low_months = int((deaths < 20_000).sum())
    figure, ax = plt.subplots(figsize=(10, 5.6))
    sns.histplot(x=deaths, bins=np.arange(0, top + 1, 10_000), color=NAVY, edgecolor="white", alpha=1,
                 ax=ax)
    for value, style in [(deaths.median(), "-"), (deaths.mean(), "--")]:
        ax.axvline(value, color="black", linestyle=style, linewidth=1.4)
    height = ax.get_ylim()[1]
    ax.set_ylim(0, height * 1.12)
    ax.text(deaths.median() - 900, height * 1.06, f"Median {deaths.median():,.0f}", ha="right", va="center")
    ax.text(deaths.mean() + 900, height * 1.06, f"Mean {deaths.mean():,.0f}", ha="left", va="center")
    set_title(ax, f"Most months were far below the peaks: {low_months} of {len(deaths)} had fewer than "
                  "20,000 COVID-19 deaths")
    ax.set_xlabel("COVID-19 deaths per month, United States (bars are 10,000 wide)")
    ax.set_ylabel("Number of months")
    ax.set_xticks(np.arange(0, top + 1, 10_000))
    ax.xaxis.set_major_formatter(FuncFormatter(thousands))
    ax.tick_params(axis="x", rotation=30)
    counts, edges = np.histogram(deaths, bins=np.arange(0, top + 1, 10_000))
    writer.save(figure, "fig04_covid_monthly_deaths_distribution",
                f"{len(deaths)} complete months, January 2020 to August 2023.",
                pd.DataFrame({"bin_from": edges[:-1], "bin_to": edges[1:], "months": counts}))


def plot_spread_by_year(df_clean: pd.DataFrame, writer: ChartWriter) -> None:
    """Chart 5 (box plot): spread of monthly COVID-19 share across jurisdictions."""
    keep = (
        (df_clean["group"] == "By Month") & (df_clean["sex"] == "All Sexes")
        & (df_clean["age_group"] == "All Ages") & (df_clean["state"] != NATIONAL)
        & ~df_clean["is_partial_period"]
    )
    rows = df_clean.loc[keep, ["year", "covid_share_pct"]]
    hidden = int(rows["covid_share_pct"].isna().sum())
    rows = rows.dropna().astype(float)
    rows["year"] = rows["year"].astype(int)
    medians = rows.groupby("year")["covid_share_pct"].median()
    sizes = rows["year"].value_counts()
    years = sorted(medians.index)
    figure, ax = plt.subplots(figsize=(10, 6))
    boxes = ax.boxplot([rows.loc[rows["year"] == year, "covid_share_pct"] for year in years],
                       positions=range(len(years)), widths=0.55, patch_artist=True,
                       medianprops={"color": "black", "linewidth": 2},
                       flierprops={"marker": "o", "markersize": 4, "alpha": 0.5})
    for box in boxes["boxes"]:
        box.set_facecolor(LIGHT_TEAL)
    set_title(ax, f"A typical jurisdiction's monthly COVID-19 share was highest in {medians.idxmax()} "
                  f"(median {medians.max():.1f}%) and fell to {medians[2023]:.1f}% in 2023")
    ax.set_xlabel("Year (n = jurisdiction-months)")
    ax.set_ylabel("Deaths involving COVID-19, % of the month's deaths")
    labels = [f"{year}{' (Jan-Aug)' if year == 2023 else ''}\nn = {sizes[year]}" for year in years]
    ax.set_xticks(range(len(years)), labels)
    ax.set_ylim(bottom=-1)
    summary = rows.groupby("year")["covid_share_pct"].describe()
    summary["hidden_counts_left_out"] = hidden
    writer.save(figure, "fig05_covid_share_spread_by_year",
                f"53 jurisdictions. {hidden} jurisdiction-months with a suppressed count are left out, "
                "so low values are slightly under-represented.", summary)


def plot_covid_influenza(monthly: pd.DataFrame, correlation: pd.DataFrame,
                         writer: ChartWriter) -> None:
    """Chart 6 (scatter): monthly COVID-19 deaths against influenza deaths."""
    pairs = correlation.loc[0, "pairs"]
    figure, ax = plt.subplots(figsize=(10, 6.4))
    for year, (colour, marker, _line) in YEAR_STYLE.items():
        rows = monthly[monthly["year"] == year]
        ax.scatter(rows["covid_deaths"].astype(float), rows["influenza_deaths"].astype(float),
                   color=colour, marker=marker, s=58, edgecolor="white", linewidth=0.6,
                   label=f"{year}{' (Jan-Aug)' if year == 2023 else ''}")
    # Both counts cover several powers of ten and none is zero, so log scales fit.
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(3, 250_000)
    ax.set_ylim(15, 9_000)
    for axis in (ax.xaxis, ax.yaxis):
        axis.set_major_locator(LogLocator(base=10))
        axis.set_major_formatter(FuncFormatter(thousands))
        axis.set_minor_formatter(NullFormatter())
    for row in monthly.head(2).itertuples():
        ax.annotate(month_label(row.start_date), (row.covid_deaths, row.influenza_deaths),
                    xytext=(9, 0), textcoords="offset points", va="center", fontsize=11)
    set_title(ax, "COVID-19 and influenza deaths had no consistent link: weak over all "
                  f"{pairs} months (Spearman {correlation.loc[0, 'spearman']:.2f}) and different each year")
    ax.set_xlabel("COVID-19 deaths per month (log scale)")
    ax.set_ylabel("Influenza deaths per month (log scale)")
    ax.legend(title="Year", loc="lower left")
    writer.save(figure, "fig06_covid_vs_influenza_monthly",
                "United States. Each point is one month. Correlation does not show cause.",
                monthly[["start_date", "year", "covid_deaths", "influenza_deaths"]])


def plot_age_heatmap(df_clean: pd.DataFrame, writer: ChartWriter) -> None:
    """Chart 7 (heatmap): COVID-19 share of deaths by age band and quarter."""
    keep = (
        (df_clean["state"] == NATIONAL) & (df_clean["sex"] == "All Sexes")
        & (df_clean["group"] == "By Month") & df_clean["age_group"].isin(AGE_BANDS)
        & (df_clean["start_date"] < "2023-07-01")
    )
    rows = df_clean.loc[keep, ["age_group", "start_date", "covid_deaths", "total_deaths"]].copy()
    rows["quarter"] = rows["start_date"].dt.to_period("Q")
    totals = rows.groupby(["age_group", "quarter"])[["covid_deaths", "total_deaths"]].sum().astype(float)
    grid = (totals["covid_deaths"] / totals["total_deaths"] * 100).unstack("quarter").reindex(AGE_BANDS)
    top_age, top_quarter = largest_cell(grid)
    under_15 = grid.loc[["Under 1 year", "1-4 years", "5-14 years"]].max().max()
    table = grid.copy()
    table.columns = [str(quarter) for quarter in table.columns]
    grid.columns = [f"Q{quarter.quarter}\n{quarter.year}" for quarter in grid.columns]
    figure, ax = plt.subplots(figsize=(11, 6.6))
    sns.heatmap(grid, annot=True, fmt=".0f", annot_kws={"size": 11},
                cmap=sns.light_palette(NAVY, as_cmap=True), vmin=0,
                linewidths=0.6, linecolor="white",
                cbar_kws={"label": "Deaths involving COVID-19, % of all deaths"}, ax=ax)
    for label, value in zip(ax.texts, grid.to_numpy().ravel(), strict=True):
        label.set_color("white" if value > 0.6 * grid.max().max() else "black")
    set_title(ax, f"COVID-19's share of deaths was highest at ages {top_age} in Q{top_quarter.quarter} "
                  f"{top_quarter.year} ({grid.max().max():.0f}%); under 15 it never "
                  f"passed {np.ceil(under_15):.0f}%",
              width=80)
    ax.set_xlabel("Quarter of death")
    ax.set_ylabel("Age group")
    ax.tick_params(length=0, labelrotation=0)
    writer.save(figure, "fig07_covid_share_age_by_quarter",
                "United States, complete quarters only (Q1 2020 to Q2 2023).", table)


def plot_pneumonia_share(share: pd.DataFrame, writer: ChartWriter) -> None:
    """Chart 8 (line): COVID-19 deaths that also involved pneumonia (not influenza), by age and year."""
    bands = share.loc["15-24 years":"85 years and over"]
    overall = share.loc["All Ages"]
    figure, ax = plt.subplots(figsize=(10, 6))
    for year in FULL_YEARS:
        colour, marker, line = YEAR_STYLE[year]
        ax.plot(range(len(bands)), bands[year], color=colour, marker=marker, linestyle=line,
                linewidth=2.2, markersize=7, label=str(year))
    set_title(ax, f"Pneumonia was recorded in {overall[2021]:.0f}% of COVID-19 deaths in 2021 and "
                  f"{overall[2022]:.0f}% in 2022, lower in every age group from 15 years")
    if not (bands[2022] < bands[2021]).all():
        raise ValueError("The title of Chart 8 no longer matches the data.")
    ax.set_xlabel("Age group")
    ax.set_ylabel("COVID-19 deaths also involving pneumonia (%)")
    ax.set_xticks(range(len(bands)), bands.index, rotation=30, ha="right")
    ax.set_ylim(0, bands.max().max() * 1.12)
    ax.legend(title="Year", loc="lower left")
    writer.save(figure, "fig08_pneumonia_share_of_covid_deaths",
                "United States. Pneumonia here excludes deaths involving influenza (CDC definition). "
                "Ages under 15 are left out because their counts are small.", share)


def write_captions(results: dict, figures_dir: Path = FIGURES_DIR) -> Path:
    """Write a scientific caption for each figure, with every number taken from the results."""
    trend, ranking = results["trend"], results["ranking"]
    peak = trend.loc[trend["covid_deaths"].idxmax()]
    corr = results["correlation"].set_index("data").loc["All complete months"]
    pneu = results["pneumonia_share"].loc["All Ages"]
    share = results["age_sex_share"]
    top_age, top_sex = largest_cell(share)
    captions = {
        "fig01": f"Monthly deaths involving COVID-19 (ICD-10 U07.1, underlying or contributing cause), "
                 f"United States, January 2020 to August 2023 (n = {len(trend)} complete months). Thin line: "
                 f"monthly count; thick line: trailing 12-month mean, which spans one full yearly cycle. "
                 f"Peak: {peak['label']} ({peak['covid_deaths']:,.0f} deaths). Recent months are "
                 "provisional and may be revised upwards.",
        "fig02": f"Proportional mortality: deaths involving COVID-19 as a percentage of all deaths, by sex "
                 f"and 11 non-overlapping age groups, United States, 2020-2022 pooled. Highest: "
                 f"{top_sex.lower()}s aged {top_age} ({share.loc[top_age, top_sex]:.1f}%). This is a share "
                 "of deaths, not a mortality rate or an individual risk.",
        "fig03": f"Proportional mortality by jurisdiction of occurrence, 2020-2022 pooled (sum of deaths "
                 f"involving COVID-19 / sum of all deaths), ten highest and ten lowest of {len(ranking)}. "
                 f"Dashed line: United States ({results['national_share']:.1f}%). New York excludes New "
                 "York City; Puerto Rico is not part of the US total. Rankings varied between years "
                 "(results/tables/s5_s6_ranking_stability.csv).",
        "fig04": f"Distribution of monthly deaths involving COVID-19, United States, {len(trend)} complete "
                 f"months. Solid line: median ({trend['covid_deaths'].median():,.0f}); dashed line: mean "
                 f"({trend['covid_deaths'].mean():,.0f}). The right skew is why the median is preferred.",
        "fig05": "Monthly proportional mortality for 53 jurisdictions, by year (box: interquartile range; "
                 "line: median; whiskers: 1.5 x IQR; points: months beyond the whiskers). Jurisdiction-"
                 "months with a suppressed count (1-9) are excluded and counted in the footnote.",
        "fig06": f"Monthly deaths involving COVID-19 against deaths involving influenza, United States "
                 f"(n = {int(corr['pairs'])} months; both axes logarithmic). "
                 f"Pearson r = {corr['pearson']:.2f}, "
                 f"Spearman rho = {corr['spearman']:.2f}. Months are serially dependent, so no significance "
                 "test is reported; association does not imply causation.",
        "fig07": "Proportional mortality (%) by age group and calendar quarter, United States, Q1 2020 to "
                 "Q2 2023, from monthly counts summed within each quarter. National counts contain no "
                 "suppressed cells.",
        "fig08": f"Deaths involving both COVID-19 and pneumonia as a percentage of deaths involving "
                 f"COVID-19, by age group and year, United States. All ages: {pneu[2020]:.1f}% (2020), "
                 f"{pneu[2021]:.1f}% (2021), {pneu[2022]:.1f}% (2022). CDC's pneumonia count (J12-J18) "
                 "excludes deaths that also involved influenza. Ages under 15 are omitted (fewer than 100 "
                 "deaths in some years).",
    }
    lines = ["# Figure captions", "", "Generated by `healthcare_analysis.py` from the computed results.", ""]
    for path in sorted(figures_dir.glob("fig*.png")):
        lines += [f"## {path.stem}", "", f"![{path.stem}]({path.name})", "",
                  captions[path.stem[:5]], ""]
    target = figures_dir / "captions.md"
    target.write_text("\n".join(lines), encoding="utf-8")
    return target
