import json
from collections import Counter

import pytest

from mapper import iso_week, map_line
from reducer import reduce_lines

THEMES = {"1", "2", "3"}  # theme 3 exists in the CSV but gets no searches below


def line(theme, results, date="2026-12-02T10:00:00", rid="R1"):
    return json.dumps({"id_recherche": rid, "date": date, "thème_id": theme, "nb_résultats": results})


def run(lines):
    """mapper -> sort -> reducer, like run_local.sh. Returns (output rows, rejected counts)."""
    mapped, rejected = [], Counter()
    for raw in lines:
        out = map_line(raw, THEMES)
        if isinstance(out, str):
            rejected[out] += 1
        else:
            mapped.append(f"{out[0]}\t{out[1]}\t1\t{out[2]}")
    return list(reduce_lines(sorted(mapped))), rejected


def test_cas_professeur_0_0_2():
    rows, rejected = run([line(1, 0), line(1, 0), line(1, 2)])
    assert rows == ["1\t2026-W49\t3\t2"]  # 3 searches, 2 without result
    assert not rejected


@pytest.mark.parametrize("date, week", [
    ("2026-12-31", "2026-W53"),
    ("2027-01-01T23:59:59", "2026-W53"),
    ("2027-01-03T23:59:59", "2026-W53"),  # Sunday: still the same week
    ("2027-01-04T00:00:00", "2027-W01"),  # Monday: new week
])
def test_iso_week_boundaries(date, week):
    assert iso_week(date) == week


def test_week_boundary_splits_counts():
    rows, _ = run([line(1, 0, "2027-01-03T23:59:59"), line(1, 5, "2027-01-04T00:00:00")])
    assert rows == ["1\t2026-W53\t1\t1", "1\t2027-W01\t1\t0"]


def test_empty_input_gives_empty_output():
    assert run([]) == ([], Counter())


def test_empty_week_and_theme_without_searches_have_no_row():
    rows, _ = run([line(1, 0, "2026-11-30"), line(1, 0, "2026-12-14")])
    assert rows == ["1\t2026-W49\t1\t1", "1\t2026-W51\t1\t1"]  # no W50 row, no row for theme 2 or 3


@pytest.mark.parametrize("raw, reason", [
    ('{"id_recherche": "broken', "malformed_json"),
    ("", "malformed_json"),
    ("[1, 2]", "missing_field"),
    (json.dumps({"id_recherche": "R1", "date": "2026-12-02", "nb_résultats": 1}), "missing_field"),
    (line(99, 1), "unknown_theme"),  # theme missing from the CSV
    (line(1, -1), "negative_results"),
    (line(1, "3"), "bad_results"),
    (line(1, True), "bad_results"),
    (line(1, 1, date="02/12/2026"), "bad_date"),
    (line(1, 1, date=None), "bad_date"),
])
def test_invalid_lines_are_counted_by_reason(raw, reason):
    rows, rejected = run([raw, line(1, 0)])
    assert rejected == Counter({reason: 1})
    assert rows == ["1\t2026-W49\t1\t1"]  # the valid line still counts


def test_theme_id_as_string_or_int_is_the_same_theme():
    rows, _ = run([line(1, 0), line("1", 4)])
    assert rows == ["1\t2026-W49\t2\t1"]


def test_several_themes_and_weeks():
    rows, _ = run([
        line(2, 0, "2026-12-07"), line(1, 3, "2026-12-07"), line(2, 9, "2026-12-01"), line(2, 0, "2026-12-08"),
    ])
    assert rows == ["1\t2026-W50\t1\t0", "2\t2026-W49\t1\t0", "2\t2026-W50\t2\t2"]
