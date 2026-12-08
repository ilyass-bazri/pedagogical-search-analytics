# Pedagogical search analytics

Which subjects are hard to find on a learning-resource platform? This project counts, for each theme and each week, how many searches were made and how many returned **zero results**, then shows the zero-result rate and the search volume on a small dashboard.

School Big Data project (ISMAGI). Stack: Hadoop Streaming 3.5.0 (Python mapper/reducer) → MongoDB 8.0 → Flask + Chart.js dashboard, on a single-node cluster in a VirtualBox VM (Ubuntu 24.04).

## The data is fictitious
- Every search is **generated** by `data/generate.py` (seeded: the same seed always gives the same file). No real user data is used.
- The "hard" themes are **planted by the generator**: *Langue amazighe* (62 % zero-result probability), *Calcul quantique* (55 %) and *Statistiques bayésiennes* (40 %). The other themes are set between 4 % and 12 %. So when the dashboard puts these three on top, it proves the pipeline finds them, not a real-world fact.
- About 0.1 % of lines are deliberately broken (bad JSON, missing field, unknown theme, negative count) to show that invalid lines are counted, not silently dropped.

## Pipeline
```mermaid
flowchart LR
  G[generate.py] --> J[searches.jsonl] & C[themes.csv]
  J --> H[(HDFS)]
  H --> M[mapper.py<br/>validate, ISO week]
  C -. -files .-> M
  M --> R[reducer.py<br/>sum per theme+week]
  R --> O[part-00000]
  O --> L[load_mongo.py<br/>upsert + index]
  L --> DB[(MongoDB<br/>stats_theme_semaine)]
  DB --> A[Flask API] --> D[Dashboard]
```

- **Week** = ISO week, Monday to Sunday, written `2026-W49`.
- **Document** (one per theme and week): `thème_id, libellé, semaine, nb_recherches, nb_sans_resultat, taux_sans_resultat`.
- **Index**: unique on `thème_id` + `semaine`, created by `load/load_mongo.py`.

## Run it (in the VM, from the repo root, venv `~/venvs/bigdata` active)
```bash
python3 data/generate.py --n 100000 --seed 42 --out-dir data/out
scripts/run_job.sh data/out/searches.jsonl data/out/themes.csv data/out/hadoop.tsv   # Hadoop job
scripts/run_local.sh data/out/searches.jsonl data/out/themes.csv data/out/local.tsv  # same job without Hadoop
python load/load_mongo.py data/out/hadoop.tsv data/out/themes.csv
python load/queries.py top 5            # also: evolution <thème_id>, volume
python -m pytest -q                     # needs MongoDB running
python dashboard/app.py                 # http://localhost:5000 (VirtualBox NAT: host 5000 -> guest 5000)
```

## Dashboard
- Headline: the theme with the highest zero-result rate.
- Grid: one row per theme (worst first), one column per week; each cell shows the zero-result rate and, below it, the number of searches. A week with no search shows "—" and 0.
- **"Difficile à trouver" highlight**: given to the 3 worst themes **only if their overall zero-result rate is at least 25 %**. The 25 % threshold is a choice made for this project, not a rule from the brief.
- Chart: evolution of one theme (searches as bars, zero-result rate as a line); click a theme to switch.
- Works offline: Chart.js 4.4.1 (MIT) is bundled in `dashboard/static/vendor/`, fonts are system fonts.

## Limitations
- Fictitious data; the conclusions are only as real as the generator's settings.
- Single-node Hadoop in a VM with 3.8 GiB RAM: it shows the method, not real cluster performance.
- The job uses 1 reducer.
- Loading a different dataset on top of an old one keeps the old theme+week documents (the loader only upserts, it never deletes).
