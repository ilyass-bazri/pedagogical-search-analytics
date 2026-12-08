#!/usr/bin/env python3
"""Hadoop Streaming mapper.

stdin : JSONL searches {id_recherche, date, thème_id, nb_résultats}
stdout: thème_id \t semaine \t 1 \t <1 if zero results else 0>
stderr: one Hadoop counter per rejected-line reason (group "validation").

Usage: mapper.py [themes.csv]   (default: themes.csv in the working dir, shipped with -files)
"""
import csv
import json
import sys
from collections import Counter
from datetime import datetime

FIELDS = ("id_recherche", "date", "thème_id", "nb_résultats")


def iso_week(date_str):
    """Week used everywhere: ISO week, Monday start, e.g. '2026-W49'."""
    year, week, _ = datetime.fromisoformat(date_str).isocalendar()
    return f"{year}-W{week:02d}"


def load_theme_ids(path):
    with open(path, encoding="utf-8", newline="") as f:
        return {row["thème_id"] for row in csv.DictReader(f)}


def map_line(line, theme_ids):
    """Return (thème_id, semaine, zero) for a valid line, or the rejection reason as a str."""
    try:
        rec = json.loads(line)
    except json.JSONDecodeError:
        return "malformed_json"
    if not isinstance(rec, dict) or any(k not in rec for k in FIELDS):
        return "missing_field"
    theme = str(rec["thème_id"])
    if theme not in theme_ids:
        return "unknown_theme"
    n = rec["nb_résultats"]
    if not isinstance(n, int) or isinstance(n, bool):
        return "bad_results"
    if n < 0:
        return "negative_results"
    try:
        week = iso_week(rec["date"])
    except (TypeError, ValueError):
        return "bad_date"
    return theme, week, int(n == 0)


def main():
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    theme_ids = load_theme_ids(sys.argv[1] if len(sys.argv) > 1 else "themes.csv")
    rejected = Counter()
    for line in sys.stdin:
        out = map_line(line, theme_ids)
        if isinstance(out, str):
            rejected[out] += 1
        else:
            print(f"{out[0]}\t{out[1]}\t1\t{out[2]}")
    # one counter line per reason at the end (not per line) to keep stderr small
    for reason, count in sorted(rejected.items()):
        print(f"reporter:counter:validation,{reason},{count}", file=sys.stderr)


if __name__ == "__main__":
    main()
