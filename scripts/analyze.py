"""Nexova support-ticket analysis (command line).

Usage:  python analyze.py incidents-COMPANY.csv [--export | --no-export] [-o results.csv]

Runs fully offline. No individual customer email is ever printed, logged or
exported: only counts leave this program.
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

# The validation/analysis logic lives in the API service so both share it.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "services" / "api"))

import shared_path  # noqa: F401, E402
from analysis import AnalysisResult, analyze_file
from nexova_shared.incident_csv import RULE_LABELS, MissingColumnsError
from reporting import SCORE_LABELS, export_csv_text, export_rows, invalid_rows, pct  # noqa: F401

WIDTH = 60
LABEL_WIDTH = 36


def _line(prefix: str, label: str, value: str, extra: str = "") -> str:
    left = f"  {prefix} {label} ".ljust(LABEL_WIDTH, ".")
    return f"{left} {value}{extra}"


def _tree(items: list[tuple[str, str, str]]) -> list[str]:
    out = []
    for i, (label, value, extra) in enumerate(items):
        prefix = "└─" if i == len(items) - 1 else "├─"
        out.append(_line(prefix, label, value, extra))
    return out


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


def write_export(result: AnalysisResult, path: Path) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        handle.write(export_csv_text(result))


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Analyse a Nexova support-ticket CSV.")
    parser.add_argument("csv_file", type=Path, help="path to the incidents CSV")
    parser.add_argument("-o", "--output", type=Path, default=Path("results.csv"),
                        help="export path (default: results.csv)")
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
    except OSError:  # permission denied, a directory, a locked file...
        print(f"Error: the file cannot be read: {args.csv_file}", file=sys.stderr)
        return 2

    print(render_report(result))

    if args.no_export:
        return 0
    if args.export:
        answer = "y"
    else:
        try:
            answer = input("Export results to CSV? [y / n]: ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            answer = "n"
    if answer in ("y", "yes"):
        try:
            write_export(result, args.output)
        except OSError:  # read-only folder, file open in Excel...
            print(f"Error: could not write the export to {args.output}. Close the file if it is open, or use -o with another path.", file=sys.stderr)
            return 1
        print(f"Results exported to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
