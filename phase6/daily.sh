#!/bin/bash
#
# daily.sh - runs one day of the Digital Games Distribution System.
#
#   1. Runs the Front End once per transaction session, each session writing its own
#      Daily Transaction File (transactions/session_NN.atf).
#   2. Concatenates those files, plus the closing empty session (a single 00 line),
#      into the Merged Daily Transaction File (merged_transactions.atf).
#   3. Runs the Back End on the merged file and yesterday's data files, writing
#      today's data files.
#
# Usage (from the phase6 folder or anywhere):
#   ./daily.sh [-i] <sessions_dir> <input_data_dir> <output_dir>
#
#   sessions_dir    folder of session input files (*.txt), run in name order;
#                   each file is what a user types in one Front End session
#   input_data_dir  holds accounts.txt, games.txt and collection.txt (yesterday's files)
#   output_dir      created for today; gets the new accounts.txt, games.txt and
#                   collection.txt, plus every intermediate file and log
#   -i              after the scripted sessions, run one more Front End session
#                   that you type in yourself (end it with Ctrl-D)
#
# Output folder layout:
#   sessions/            copy of the session inputs that were run
#   frontend_logs/       what the Front End printed for each session
#   transactions/        one Daily Transaction File per session
#   merged_transactions.atf
#   backend_log.txt      what the Back End printed (failed-constraint log)
#   accounts.txt games.txt collection.txt   the new data files

set -u

SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
FRONTEND_DIR="$SCRIPT_DIR/frontend"
FRONTEND="$FRONTEND_DIR/distribution-system"
BACKEND="$SCRIPT_DIR/backend/main.py"
PYTHON=${PYTHON:-python3}

interactive=0
if [ "${1:-}" = "-i" ]; then
    interactive=1
    shift
fi
if [ $# -ne 3 ]; then
    echo "Usage: $0 [-i] <sessions_dir> <input_data_dir> <output_dir>" >&2
    exit 2
fi
SESSIONS_DIR=$1
INPUT_DIR=$2
OUTPUT_DIR=$3

for f in accounts.txt games.txt collection.txt; do
    if [ ! -f "$INPUT_DIR/$f" ]; then
        echo "Missing input data file: $INPUT_DIR/$f" >&2
        exit 1
    fi
done
if [ ! -d "$SESSIONS_DIR" ]; then
    echo "Missing sessions folder: $SESSIONS_DIR" >&2
    exit 1
fi
if [ -e "$OUTPUT_DIR" ]; then
    echo "Output folder already exists: $OUTPUT_DIR (choose another or delete it)" >&2
    exit 1
fi

# Build the Front End if it is missing or older than its source.
if [ ! -x "$FRONTEND" ] || [ -n "$(find "$FRONTEND_DIR" -name '*.cpp' -newer "$FRONTEND" -o -name '*.h' -newer "$FRONTEND")" ]; then
    echo "Building Front End"
    g++ -std=c++17 -Wall -o "$FRONTEND" "$FRONTEND_DIR"/*.cpp || exit 1
fi

mkdir -p "$OUTPUT_DIR/sessions" "$OUTPUT_DIR/frontend_logs" "$OUTPUT_DIR/transactions"
ACCOUNTS="$INPUT_DIR/accounts.txt"
GAMES="$INPUT_DIR/games.txt"
COLLECTION="$INPUT_DIR/collection.txt"

# ---- 1. one Front End run per session -------------------------------------
session=0
run_session() {   # $1 = input file, or "-" for the keyboard
    session=$((session + 1))
    name=$(printf 'session_%02d' "$session")
    transaction_file="$OUTPUT_DIR/transactions/$name.atf"
    if [ "$1" = "-" ]; then
        echo "--- $name: interactive, type commands (Ctrl-D to finish) ---"
        "$FRONTEND" "$ACCOUNTS" "$GAMES" "$COLLECTION" "$transaction_file" | tee "$OUTPUT_DIR/frontend_logs/$name.log"
    else
        cp "$1" "$OUTPUT_DIR/sessions/$name.txt"
        "$FRONTEND" "$ACCOUNTS" "$GAMES" "$COLLECTION" "$transaction_file" \
            < "$1" > "$OUTPUT_DIR/frontend_logs/$name.log"
    fi
    # The Front End only creates the file when it records something.
    [ -f "$transaction_file" ] || : > "$transaction_file"
    echo "  $name: $(wc -l < "$transaction_file" | tr -d ' ') transaction line(s)"
}

echo "Front End sessions from $SESSIONS_DIR"
found=0
for input in "$SESSIONS_DIR"/*.txt; do
    [ -e "$input" ] || continue
    found=1
    run_session "$input"
done
if [ $interactive -eq 1 ]; then
    run_session -
fi
if [ $found -eq 0 ] && [ $interactive -eq 0 ]; then
    echo "No session files (*.txt) in $SESSIONS_DIR" >&2
    exit 1
fi

# ---- 2. merge, ending with an empty session (just a 00 line) --------------
MERGED="$OUTPUT_DIR/merged_transactions.atf"
cat "$OUTPUT_DIR"/transactions/session_*.atf > "$MERGED"
printf '%-2s %-15s %-2s %09.2f\n' 00 "" "" 0 >> "$MERGED"
echo "Merged $(wc -l < "$MERGED" | tr -d ' ') line(s) into $MERGED"

# ---- 3. Back End -----------------------------------------------------------
"$PYTHON" "$BACKEND" "$MERGED" "$ACCOUNTS" "$GAMES" "$COLLECTION" \
    "$OUTPUT_DIR/accounts.txt" "$OUTPUT_DIR/games.txt" "$OUTPUT_DIR/collection.txt" \
    > "$OUTPUT_DIR/backend_log.txt" 2>&1
status=$?
if [ -s "$OUTPUT_DIR/backend_log.txt" ]; then
    echo "Back End log:"
    sed 's/^/  /' "$OUTPUT_DIR/backend_log.txt"
fi
if [ $status -ne 0 ]; then
    echo "Back End stopped with a fatal error (exit $status); no new data files for this day." >&2
    exit $status
fi
echo "New data files written to $OUTPUT_DIR"
