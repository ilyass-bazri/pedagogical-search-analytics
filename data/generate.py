"""Seeded generator of FICTITIOUS searches (JSONL) and themes (CSV).

Usage: python3 data/generate.py --n 100000 --seed 42 --out-dir data/out
"""
import argparse
import csv
import json
import random
from datetime import datetime, timedelta
from pathlib import Path

# (thème_id, libellé, probability that a search returns zero results)
THEMES = [
    (1, "Algèbre linéaire", 0.05),
    (2, "Probabilités", 0.08),
    (3, "Programmation Python", 0.04),
    (4, "Bases de données", 0.06),
    (5, "Réseaux informatiques", 0.10),
    (6, "Calcul quantique", 0.55),  # deliberately hard to find
    (7, "Histoire des sciences", 0.12),
    (8, "Langue amazighe", 0.62),  # deliberately hard to find
    (9, "Statistiques bayésiennes", 0.40),  # deliberately hard to find
    (10, "Méthodologie de recherche", 0.07),
]

# kinds of bad lines, so the mapper's validation has something to count
MALFORMED = [
    lambda i: '{"id_recherche": "broken',  # malformed JSON
    lambda i: json.dumps({"id_recherche": f"R{i:08d}", "date": "2026-11-02T10:00:00", "nb_résultats": 3}),  # missing thème_id
    lambda i: json.dumps({"id_recherche": f"R{i:08d}", "date": "2026-11-02T10:00:00", "thème_id": 99, "nb_résultats": 3}),  # unknown theme
    lambda i: json.dumps({"id_recherche": f"R{i:08d}", "date": "2026-11-02T10:00:00", "thème_id": 1, "nb_résultats": -4}),  # negative
]


def generate(n, seed, start, weeks, malformed_rate):
    """Yield n JSONL lines. Same arguments -> same lines."""
    rng = random.Random(seed)
    span = weeks * 7 * 24 * 3600
    for i in range(1, n + 1):
        if rng.random() < malformed_rate:
            yield rng.choice(MALFORMED)(i)
            continue
        theme_id, _, zero_rate = rng.choice(THEMES)
        when = start + timedelta(seconds=rng.randrange(span))
        results = 0 if rng.random() < zero_rate else rng.randint(1, 50)
        yield json.dumps(
            {"id_recherche": f"R{i:08d}", "date": when.isoformat(), "thème_id": theme_id, "nb_résultats": results},
            ensure_ascii=False,
        )


def write_files(out_dir, n, seed, start, weeks, malformed_rate):
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "themes.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["thème_id", "libellé"])
        w.writerows((t, label) for t, label, _ in THEMES)
    with open(out / "searches.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for line in generate(n, seed, start, weeks, malformed_rate):
            f.write(line + "\n")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--n", type=int, default=100_000, help="number of searches")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--start", default="2026-09-07", help="first day (YYYY-MM-DD)")
    p.add_argument("--weeks", type=int, default=16)
    p.add_argument("--malformed-rate", type=float, default=0.001)
    p.add_argument("--out-dir", default="data/out")
    a = p.parse_args()
    write_files(a.out_dir, a.n, a.seed, datetime.fromisoformat(a.start), a.weeks, a.malformed_rate)


if __name__ == "__main__":
    main()
