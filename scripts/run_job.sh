#!/usr/bin/env bash
# Run the mapper/reducer on Hadoop (HDFS + YARN) with Hadoop Streaming.
# Usage: scripts/run_job.sh <searches.jsonl> <themes.csv> <output.tsv>
# Each run uses a new HDFS folder (nothing is deleted); the job log goes to logs/.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
run="run-$(date +%Y%m%d-%H%M%S)"
hdfs_dir="/user/$USER/recherches/$run"
log="$root/logs/$run.log"
mkdir -p "$root/logs"

hdfs dfs -mkdir -p "$hdfs_dir/input"
hdfs dfs -put "$1" "$hdfs_dir/input/"

# key = first 2 fields (thème_id, semaine) so all lines of one theme+week meet in one reduce call
# shortcut: 1 reducer keeps a single sorted output file, raise it if the data stops fitting one reducer
hadoop jar "$HADOOP_HOME/share/hadoop/tools/lib/hadoop-streaming-3.5.0.jar" \
  -D mapreduce.job.name="recherches-$run" \
  -D stream.num.map.output.key.fields=2 \
  -D mapreduce.job.reduces=1 \
  -files "$root/mapreduce/mapper.py,$root/mapreduce/reducer.py,$2" \
  -mapper "python3 mapper.py $(basename "$2")" \
  -reducer "python3 reducer.py" \
  -input "$hdfs_dir/input" \
  -output "$hdfs_dir/output" 2>&1 | tee "$log"

hdfs dfs -cat "$hdfs_dir/output/part-*" > "$3"
echo "--- rejected lines (validation counters):"
grep -E '^\s+(malformed_json|missing_field|unknown_theme|bad_results|negative_results|bad_date)=' "$log" || echo "none"
echo "wrote $(wc -l < "$3") lines to $3 (HDFS: $hdfs_dir, log: $log)"
