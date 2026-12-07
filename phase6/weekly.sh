#!/bin/bash
#
# weekly.sh - runs five days of the Digital Games Distribution System by calling
# daily.sh once per day. Day 1 starts from data/initial; every later day starts from
# the accounts, games and collection files the previous day's Back End wrote.
#
# Usage:
#   ./weekly.sh [run_name]
#
# Each day's sessions come from sessions/day1 ... sessions/day5. Results go to
# runs/<run_name>/day1 ... day5 (run_name defaults to the date and time), each holding
# that day's merged transaction file and the new accounts.txt, games.txt and
# collection.txt (see daily.sh for the full layout).

set -u

SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
RUN_NAME=${1:-week_$(date +%Y-%m-%d_%H-%M-%S)}
case "$RUN_NAME" in
    */*|.|..) echo "Run name must be a simple folder name: $RUN_NAME" >&2; exit 2 ;;
esac
RUN_DIR="$SCRIPT_DIR/runs/$RUN_NAME"
if [ -e "$RUN_DIR" ]; then
    echo "Run folder already exists: $RUN_DIR" >&2
    exit 1
fi
mkdir -p "$RUN_DIR"

previous="$SCRIPT_DIR/data/initial"
for day in 1 2 3 4 5; do
    echo "================ Day $day ================"
    "$SCRIPT_DIR/daily.sh" "$SCRIPT_DIR/sessions/day$day" "$previous" "$RUN_DIR/day$day" || {
        echo "Day $day failed; stopping the week." >&2
        exit 1
    }
    previous="$RUN_DIR/day$day"
done
echo "Week finished: results in $RUN_DIR"
