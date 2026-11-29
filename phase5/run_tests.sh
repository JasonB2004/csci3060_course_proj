#!/usr/bin/env bash
# Runs the Phase 5 unit tests and saves the results under outputs/<run name>/.
#
#   ./run_tests.sh                 # Run 2: tests on the fixed back end (phase5/backend) + coverage
#   ./run_tests.sh phase4          # Run 1: same tests on the original Phase 4 back end
#
# Needs pytest and pytest-cov (pip install pytest pytest-cov).
set -u
cd "$(dirname "$0")"
PYTHON="${PYTHON:-python3}"

if [ "${1:-}" = "phase4" ]; then
    RUN="run1_phase4_backend"
    export BACKEND_DIR="../phase4/backend"
    # find_user / find_game / owns_game were added by the Phase 5 fixes, so they don't exist yet.
    EXTRA=(-k "not TestFindUser and not TestFindGame and not TestOwnsGame")
    COV=()
else
    RUN="run2_fixed_backend"
    unset BACKEND_DIR
    EXTRA=()
    COV=(--cov=backend --cov-branch --cov-report=term-missing --cov-report=html:"outputs/$RUN/coverage_html")
fi

mkdir -p "outputs/$RUN"
"$PYTHON" -m pytest -p no:cacheprovider -rfEx "${EXTRA[@]+"${EXTRA[@]}"}" "${COV[@]+"${COV[@]}"}" \
    --junitxml="outputs/$RUN/results.xml" 2>&1 | tee "outputs/$RUN/pytest_output.txt"
echo "Saved to outputs/$RUN/"
