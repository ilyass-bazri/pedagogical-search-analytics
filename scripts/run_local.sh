#!/usr/bin/env bash
# Same pipeline as Hadoop, without Hadoop: mapper | sort | reducer.
# Usage: scripts/run_local.sh <searches.jsonl> <themes.csv> <output.tsv>
set -euo pipefail
root="$(dirname "$0")/.."
python3 "$root/mapreduce/mapper.py" "$2" < "$1" | LC_ALL=C sort | python3 "$root/mapreduce/reducer.py" > "$3"
echo "wrote $(wc -l < "$3") lines to $3"
