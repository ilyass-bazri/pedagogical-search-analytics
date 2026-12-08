from collections import Counter
from datetime import datetime

from generate import THEMES, generate, write_files
from mapper import load_theme_ids, map_line

START = datetime(2026, 9, 7)


def test_same_seed_same_data(tmp_path):
    write_files(tmp_path / "a", 2000, 7, START, 4, 0.01)
    write_files(tmp_path / "b", 2000, 7, START, 4, 0.01)
    for name in ("searches.jsonl", "themes.csv"):
        assert (tmp_path / "a" / name).read_bytes() == (tmp_path / "b" / name).read_bytes()


def test_output_is_valid_for_the_mapper(tmp_path):
    write_files(tmp_path, 3000, 1, START, 4, 0.0)
    theme_ids = load_theme_ids(tmp_path / "themes.csv")
    assert theme_ids == {str(t) for t, _, _ in THEMES}
    lines = (tmp_path / "searches.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 3000
    outs = [map_line(raw, theme_ids) for raw in lines]
    assert all(isinstance(o, tuple) for o in outs)
    weeks = {o[1] for o in outs}
    assert weeks == {"2026-W37", "2026-W38", "2026-W39", "2026-W40"}  # 4 weeks from Monday 7 Sep


def test_hard_themes_have_higher_zero_rate():
    theme_ids = {str(t) for t, _, _ in THEMES}
    total, zero = Counter(), Counter()
    for raw in generate(20000, 3, START, 4, 0.0):
        theme, _, z = map_line(raw, theme_ids)
        total[theme] += 1
        zero[theme] += z
    rate = {t: zero[t] / total[t] for t in total}
    worst3 = sorted(rate, key=rate.get, reverse=True)[:3]
    assert set(worst3) == {"6", "8", "9"}


def test_malformed_lines_are_generated_and_rejected():
    theme_ids = {str(t) for t, _, _ in THEMES}
    outs = [map_line(raw, theme_ids) for raw in generate(5000, 5, START, 4, 0.05)]
    reasons = {o for o in outs if isinstance(o, str)}
    assert reasons == {"malformed_json", "missing_field", "unknown_theme", "negative_results"}
