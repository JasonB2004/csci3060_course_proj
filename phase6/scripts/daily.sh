#!/usr/bin/env bash
#
# daily.sh - runs one day of the Digital Games Distribution System.
#
#   1. Runs the Front End once per transaction session, each with yesterday's
#      accounts, games and collection files, saving each session's Daily
#      Transaction File separately.
#   2. Concatenates them into the Merged Daily Transaction File, ending with an
#      empty session (a single 00 line), as the project requirements say.
#   3. Runs the Back End on the merged file to make today's new files.
#
# Usage:
#   scripts/daily.sh [-i] <sessions_dir> <in_dir> <out_dir>
#
#   sessions_dir  folder of session_*.txt files (Front End input, one session each)
#   in_dir        folder with yesterday's accounts.txt, games.txt, collection.txt
#   out_dir       created if needed; gets
#                   transactions/session_NN.txt   Daily Transaction File per session
#                   terminal/session_NN.out       Front End terminal output per session
#                   merged_transactions.txt       Merged Daily Transaction File
#                   backend.log                   Back End terminal output (failed constraints)
#                   accounts.txt games.txt collection.txt   the new files
#   -i            also run one extra session typed at the keyboard, after the files
#
# The Front End and Back End are separate programs that only share text files.

set -euo pipefail

interactive=0
if [ "${1:-}" = "-i" ]; then
    interactive=1
    shift
fi

if [ $# -ne 3 ]; then
    echo "Usage: $0 [-i] <sessions_dir> <in_dir> <out_dir>" >&2
    exit 2
fi

SCRIPT_DIR=$(cd "$(dirname "$0")" && pwd)
PHASE_DIR=$(cd "$SCRIPT_DIR/.." && pwd)
FRONTEND_SRC="$PHASE_DIR/frontend/frontend_code"
FRONTEND="$FRONTEND_SRC/distribution-system"
BACKEND="$PHASE_DIR/backend/main.py"

SESSIONS_DIR=$(cd "$1" && pwd)
IN_DIR=$(cd "$2" && pwd)
mkdir -p "$3"
OUT_DIR=$(cd "$3" && pwd)

for f in accounts.txt games.txt collection.txt; do
    if [ ! -f "$IN_DIR/$f" ]; then
        echo "daily.sh: missing input file $IN_DIR/$f" >&2
        exit 1
    fi
done

# ---- build the Front End if it is missing or older than its sources ----
needs_build=0
if [ ! -x "$FRONTEND" ]; then
    needs_build=1
else
    for src in "$FRONTEND_SRC"/*.cpp "$FRONTEND_SRC"/*.h; do
        if [ "$src" -nt "$FRONTEND" ]; then needs_build=1; break; fi
    done
fi
if [ "$needs_build" -eq 1 ]; then
    echo "Building Front End: $FRONTEND"
    g++ -std=c++17 -o "$FRONTEND" "$FRONTEND_SRC"/*.cpp
fi

mkdir -p "$OUT_DIR/transactions" "$OUT_DIR/terminal"
rm -f "$OUT_DIR"/transactions/session_*.txt "$OUT_DIR"/terminal/session_*.out

# ---- step 1: one Front End run per session ----
run_session() {
    local name="$1" input="$2"
    local atf="$OUT_DIR/transactions/$name.txt"
    "$FRONTEND" "$IN_DIR/accounts.txt" "$IN_DIR/games.txt" "$IN_DIR/collection.txt" "$atf" \
        < "$input" > "$OUT_DIR/terminal/$name.out"
    # The Front End only creates the file when it records something.
    [ -f "$atf" ] || : > "$atf"
}

session_count=0
for session in "$SESSIONS_DIR"/session_*.txt; do
    [ -e "$session" ] || continue
    name=$(basename "$session" .txt)
    run_session "$name" "$session"
    session_count=$((session_count + 1))
done

if [ "$interactive" -eq 1 ]; then
    name=$(printf 'session_%02d_interactive' $((session_count + 1)))
    echo "Interactive session: type Front End commands, end with logout then Ctrl+D."
    "$FRONTEND" "$IN_DIR/accounts.txt" "$IN_DIR/games.txt" "$IN_DIR/collection.txt" \
        "$OUT_DIR/transactions/$name.txt" | tee "$OUT_DIR/terminal/$name.out"
    [ -f "$OUT_DIR/transactions/$name.txt" ] || : > "$OUT_DIR/transactions/$name.txt"
    session_count=$((session_count + 1))
fi

if [ "$session_count" -eq 0 ]; then
    echo "daily.sh: no session_*.txt files in $SESSIONS_DIR" >&2
    exit 1
fi

# ---- step 2: merge, ending with an empty session (just a 00 line) ----
MERGED="$OUT_DIR/merged_transactions.txt"
cat "$OUT_DIR"/transactions/session_*.txt > "$MERGED"
printf '%-2s %-15s %-2s %09.2f\n' "00" "" "" 0 >> "$MERGED"

# ---- step 3: Back End ----
set +e
python3 "$BACKEND" "$MERGED" \
    "$IN_DIR/accounts.txt" "$IN_DIR/games.txt" "$IN_DIR/collection.txt" \
    "$OUT_DIR/accounts.txt" "$OUT_DIR/games.txt" "$OUT_DIR/collection.txt" \
    > "$OUT_DIR/backend.log" 2>&1
status=$?
set -e
cat "$OUT_DIR/backend.log"
if [ "$status" -ne 0 ]; then
    echo "daily.sh: Back End failed (exit $status), see $OUT_DIR/backend.log" >&2
    exit 1
fi
for f in accounts.txt games.txt collection.txt; do
    if [ ! -f "$OUT_DIR/$f" ]; then
        echo "daily.sh: Back End did not write $OUT_DIR/$f" >&2
        exit 1
    fi
done

echo "Daily run done: $session_count session(s), $(grep -c '' "$MERGED") merged line(s), $(grep -c '^ERROR' "$OUT_DIR/backend.log" || true) Back End error(s) -> $OUT_DIR"
