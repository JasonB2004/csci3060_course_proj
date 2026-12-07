#!/usr/bin/env bash
#
# weekly.sh - runs five days of the Digital Games Distribution System by calling
# daily.sh once per day. Day 1 starts from data/day0; every later day starts from
# the files the previous day's Back End wrote.
#
# Usage:
#   scripts/weekly.sh [run_name]          run_name defaults to the date and time
#
# Output: runs/<run_name>/day0           copy of the starting files
#         runs/<run_name>/dayN           everything daily.sh writes for day N
#                                        (its accounts.txt, games.txt, collection.txt
#                                         are the input to day N+1)

set -euo pipefail

SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
PHASE_DIR=$(cd "$SCRIPT_DIR/.." && pwd)
RUN_NAME=${1:-$(date +%Y-%m-%d_%H-%M-%S)}
case "$RUN_NAME" in
    */*|.|..|"") echo "Run name must be a simple folder name: $RUN_NAME" >&2; exit 2 ;;
esac
RUN_DIR="$PHASE_DIR/runs/$RUN_NAME"
DAYS=5

if [ -e "$RUN_DIR" ]; then
    echo "Run folder already exists: $RUN_DIR (pick another name or delete it)" >&2
    exit 1
fi

mkdir -p "$RUN_DIR/day0"
cp "$PHASE_DIR"/data/day0/{accounts,games,collection}.txt "$RUN_DIR/day0/"

for day in $(seq 1 "$DAYS"); do
    echo "================ Day $day ================"
    "$SCRIPT_DIR/daily.sh" "$PHASE_DIR/sessions/day$day" "$RUN_DIR/day$((day - 1))" "$RUN_DIR/day$day"
done

echo "================ Summary ================"
for day in $(seq 1 "$DAYS"); do
    d="$RUN_DIR/day$day"
    printf 'Day %d: %2d sessions, %2d accounts, %2d games for sale, %2d owned games, %d Back End error(s)\n' \
        "$day" "$(ls "$d"/transactions | wc -l)" \
        "$(( $(grep -c '' "$d/accounts.txt") - 1 ))" \
        "$(( $(grep -c '' "$d/games.txt") - 1 ))" \
        "$(( $(grep -c '' "$d/collection.txt") - 1 ))" \
        "$(grep -c '^ERROR' "$d/backend.log" || true)"
done
echo "Weekly run saved in $RUN_DIR"
