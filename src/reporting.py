"""Console report helpers: every result is printed with a heading and a fixed layout."""

import textwrap

import pandas as pd

from src.config import MONTHS


def print_title(text: str) -> None:
    """Print a wide heading that marks the start of a stage."""
    print("\n" + "=" * 100)
    print(text)
    print("=" * 100)


def print_heading(text: str) -> None:
    """Print a smaller heading above one result."""
    print(f"\n--- {text} ---")


def print_table(table: pd.DataFrame, decimals: int = 1, index: bool = True) -> None:
    """Print a table with thousands commas and a fixed number of decimals."""
    print(table.to_string(
        index=index, na_rep="-",
        float_format=lambda value: f"{value:,.{decimals}f}",
        formatters={column: "{:,}".format for column in table.columns
                    if pd.api.types.is_integer_dtype(table[column])
                    and not table[column].isna().any()},
    ))


def print_note(text: str) -> None:
    """Print an explanation, wrapped so that it fits in a screenshot."""
    print(textwrap.fill(text, width=98, subsequent_indent="  "))


def print_check(number: int, name: str, method: str, affected: int, total: int,
                meaning: str, action: str) -> dict:
    """Print the result of one quality check in the same layout every time, and return it."""
    print(f"\nCHECK {number} - {name.upper()}")
    print(f"  Method   : {method}")
    print(f"  Affected : {affected:,} of {total:,} rows ({affected / total:.1%})")
    for label, text in [("Meaning ", meaning), ("Action  ", action)]:
        print(textwrap.fill(text, width=98, initial_indent=f"  {label} : ",
                            subsequent_indent=" " * 13))
    return {"check": number, "name": name, "method": method, "rows_affected": affected,
            "rows_total": total, "percent": round(affected / total * 100, 2),
            "meaning": meaning, "action": action}


def print_question(number: int, kind: str, question: str, population: str,
                   variables: str, method: str) -> None:
    """Print the question and the exact data used, so that each answer stands alone."""
    print("\n" + "-" * 100)
    print(textwrap.fill(f"QUESTION {number} - {kind.upper()}: {question}", width=98))
    print("-" * 100)
    for label, text in [("Data used", population), ("Variables", variables), ("Method   ", method)]:
        print(textwrap.fill(text, width=98, initial_indent=f"{label} : ", subsequent_indent=" " * 12))


def month_label(date: pd.Timestamp) -> str:
    """Format a date as, for example, 'Jan 2021'."""
    return f"{MONTHS[date.month - 1]} {date.year}"
