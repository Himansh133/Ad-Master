"""Run a local review without sending data to an ad provider."""
import argparse
import csv
import json
from datetime import date
from pathlib import Path

from .audit import Goal, audit, export_csv, read_csv


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("terms", type=Path, help="Canonical daily terms CSV")
    parser.add_argument("--campaigns", type=Path, help="Daily totals under identical filters")
    parser.add_argument("--as-of", type=date.fromisoformat, required=True)
    parser.add_argument("--target-micros", type=int, required=True)
    parser.add_argument("--lag-days", type=int, required=True)
    parser.add_argument("--currency", required=True)
    parser.add_argument("--event", required=True)
    parser.add_argument("--mode", choices=["unknown", "action_credit", "binary_verified"],
                        default="action_credit", help="Use binary_verified only for verified click outcomes")
    parser.add_argument("--tracking-verified", action="store_true", help="Enable performance findings")
    parser.add_argument("--protect", action="append", default=[], help="Additional protected phrase")
    parser.add_argument("--unrelated", action="append", default=[], help="Confirmed irrelevant phrase")
    parser.add_argument("--approve", action="append", help="Current approval ID, repeat for each keyword")
    parser.add_argument("--export", type=Path, help="New manual review CSV path")
    args = parser.parse_args()
    if bool(args.approve) != bool(args.export):
        parser.error("--approve and --export must be used together")
    goal = Goal(args.target_micros, args.lag_days, args.mode, args.tracking_verified,
                ("free trial", *args.protect), tuple(args.unrelated), args.event, args.currency)
    try:
        rows = read_csv(args.terms)
        totals = read_csv(args.campaigns, campaigns=True) if args.campaigns else None
        report = audit(rows, goal, args.as_of, totals)
        if args.export:
            export_csv(report, args.approve, args.export)
            report["exported_ids"] = args.approve
        print(json.dumps(report, indent=2, ensure_ascii=False))
    except (ValueError, OverflowError, OSError, csv.Error) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
