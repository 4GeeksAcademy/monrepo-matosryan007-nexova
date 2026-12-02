"""Nexova support-ticket analysis (command line).

Usage:  python analyze.py incidents.csv [--export | --no-export] [-o results.csv]

Runs fully offline. No individual customer email is ever printed, logged or
exported: only counts leave this program.
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

from analysis import AnalysisResult, MissingColumnsError, analyze_file
from models import RULE_LABELS, Rule

WIDTH = 60
LABEL_WIDTH = 36
SCORE_LABELS = {
    1: "Very dissatisfied",
    2: "Dissatisfied",
    3: "Neutral",
    4: "Satisfied",
    5: "Very satisfied",
}
# These four always show (as in the briefing); the others only when non-zero.
ALWAYS_SHOWN = (
    Rule.MISSING_CLIENT_COMPANY,
    Rule.INVALID_CATEGORY,
    Rule.INVALID_EMAIL,
    Rule.CLOSED_NO_SCORE,
)


def pct(count: int, total: int) -> float:
    return 100 * count / total if total else 0.0


def _line(prefix: str, label: str, value: str, extra: str = "") -> str:
    left = f"  {prefix} {label} ".ljust(LABEL_WIDTH, ".")
    return f"{left} {value}{extra}"


def _tree(items: list[tuple[str, str, str]]) -> list[str]:
    out = []
    for i, (label, value, extra) in enumerate(items):
        prefix = "└─" if i == len(items) - 1 else "├─"
        out.append(_line(prefix, label, value, extra))
    return out


def invalid_rows(result: AnalysisResult) -> list[tuple[Rule, int]]:
    return [
        (rule, count)
        for rule, count in result.invalid_by_rule.items()
        if rule in ALWAYS_SHOWN or count > 0
    ]


def render_report(result: AnalysisResult) -> str:
    bar = "=" * WIDTH
    valid = result.valid_records
    lines = [
        bar,
        "  NEXOVA — SUPPORT TICKET ANALYSIS",
        f"  Source file: {result.source_file}",
        bar,
        "",
        f"TOTAL RECORDS IN FILE .......... {result.total_records}",
        f"  ├─ Valid records ................ {valid}",
        f"  └─ Invalid / incomplete .......... {result.invalid_records}",
        "",
        "INVALID RECORDS BREAKDOWN",
        *_tree([(RULE_LABELS[r], str(n), "") for r, n in invalid_rows(result)]),
        "",
        "BREAKDOWN BY CATEGORY (valid records)",
        *_tree([(c.value, str(n), f"  ({pct(n, valid):.1f}%)") for c, n in result.by_category.items()]),
        "",
        "BREAKDOWN BY STATUS (valid records)",
        *_tree([(s.value, str(n), f"  ({pct(n, valid):.1f}%)") for s, n in result.by_status.items()]),
        "",
        "SATISFACTION INDEX (closed tickets)",
        f"  Scored tickets: {result.scored_closed} of {result.closed_valid}",
        "  Average score: "
        + (f"{result.average_score:.2f} / 5.00" if result.average_score is not None else "n/a"),
        *_tree([(f"Score {s} ({SCORE_LABELS[s]})", str(n), "") for s, n in result.score_counts.items()]),
        "",
        bar,
    ]
    return "\n".join(lines)


def export_rows(result: AnalysisResult) -> list[tuple[str, str, str, str]]:
    """One metric per row: (section, metric, value, percent_of_valid)."""
    valid = result.valid_records
    rows = [
        ("Summary", "Total records", str(result.total_records), ""),
        ("Summary", "Valid records", str(valid), ""),
        ("Summary", "Invalid records", str(result.invalid_records), ""),
    ]
    rows += [("Invalid records", RULE_LABELS[r], str(n), "") for r, n in invalid_rows(result)]
    rows += [("Category", c.value, str(n), f"{pct(n, valid):.1f}") for c, n in result.by_category.items()]
    rows += [("Status", s.value, str(n), f"{pct(n, valid):.1f}") for s, n in result.by_status.items()]
    rows += [
        ("Satisfaction", "Closed tickets", str(result.closed_valid), ""),
        ("Satisfaction", "Scored tickets", str(result.scored_closed), ""),
        (
            "Satisfaction",
            "Average score",
            f"{result.average_score:.2f}" if result.average_score is not None else "",
            "",
        ),
    ]
    rows += [
        ("Satisfaction", f"Score {s} ({SCORE_LABELS[s]})", str(n), "")
        for s, n in result.score_counts.items()
    ]
    return rows


def write_export(result: AnalysisResult, path: Path) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["section", "metric", "value", "percent_of_valid"])
        writer.writerows(export_rows(result))


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Analyse a Nexova support-ticket CSV.")
    parser.add_argument("csv_file", type=Path, help="path to the incidents CSV")
    parser.add_argument("-o", "--output", type=Path, default=Path("incident_analysis_results.csv"),
                        help="export path (default: incident_analysis_results.csv)")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--export", action="store_true", help="export without asking")
    group.add_argument("--no-export", action="store_true", help="do not export and do not ask")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")  # box-drawing characters on Windows
    args = parse_args(argv)

    # Error messages below deliberately never include row contents.
    try:
        result = analyze_file(args.csv_file)
    except FileNotFoundError:
        print(f"Error: file not found: {args.csv_file}", file=sys.stderr)
        return 2
    except MissingColumnsError as exc:
        print(f"Error: the CSV is missing required columns: {exc}", file=sys.stderr)
        return 2
    except (UnicodeDecodeError, csv.Error):
        print("Error: the file is not a readable UTF-8 CSV.", file=sys.stderr)
        return 2

    print(render_report(result))

    if args.no_export:
        return 0
    if args.export:
        answer = "y"
    else:
        try:
            answer = input("Export results to CSV? [y / n]: ").strip().lower()
        except EOFError:
            answer = "n"
    if answer in ("y", "yes"):
        write_export(result, args.output)
        print(f"Results exported to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
