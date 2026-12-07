# CSCI 3060U Phase 6: Integration and Delivery (Group 35: Jason Badwal, Emma Zhu)

Front End C (C++) and our Back End (Python) run together as a five-day Digital Games
Distribution System. The two programs stay separate and only share text files. The full user
guide, the integration defect report and our assumptions are in
`docs/Phase 6 Integration Report.pdf`.

Needs bash, g++ (C++17) and Python 3.9+. Run everything from this folder.

```bash
scripts/weekly.sh my_week                         # five days -> runs/my_week/day0..day5
python3 scripts/check_files.py runs/my_week/day*  # check the format of every output file

scripts/daily.sh sessions/day1 data/day0 runs/test/day1      # one day
scripts/daily.sh -i sessions/day1 data/day0 runs/test/day1   # one day plus a typed session

# Front End by hand
g++ -std=c++17 -o frontend/frontend_code/distribution-system frontend/frontend_code/*.cpp
frontend/frontend_code/distribution-system data/day0/accounts.txt data/day0/games.txt \
    data/day0/collection.txt my_transactions.txt

# Back End by hand
python3 backend/main.py <merged> <old_accounts> <old_games> <old_collection> \
    <new_accounts> <new_games> <new_collection>

# Tests
frontend/frontend_transaction_tests/scripts/run_tests.sh my_run
frontend/frontend_transaction_tests/scripts/compare_outputs.sh my_run
python3 -m pytest -v
```

| Path | Contents |
|---|---|
| `frontend/frontend_code/` | Front End C source |
| `frontend/frontend_transaction_tests/` | Front End tests, including the account manager tests in `frontend_transactions/accountmanager/` |
| `backend/` | Back End source |
| `tests/`, `pytest.ini` | Back End unit tests (Phase 5 tests plus `test_integration_fixes.py`) |
| `scripts/` | `daily.sh`, `weekly.sh`, `check_files.py` |
| `data/day0/` | starting accounts, games and collection files |
| `sessions/day1..day5/` | Front End input, one file per session; `sessions/expected_flow.md` gives the expected result of each day |
| `runs/final/` | the submitted Weekly run (`runs/week1/` is the run before the integration fixes) |
| `docs/` | integration report (source `phase6_report.md`, built by `build_report.sh`), test results, GenAI disclosure |
