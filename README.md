# CSCI3060U — Digital Games Distribution System (Fall 2026)

Team: Group 35 — Jason Badwal, Emma Zhu

| Phase | Due | Folder |
|---|---|---|
| 1. Front End Requirements (tests) | Oct 2 | `phase1/` |
| 2. Front End Rapid Prototype | Oct 19 | `phase2/` |
| 3. Front End Requirements Testing | Nov 7 | `phase3/` |
| 4. Back End Rapid Prototype | Nov 20 | `phase4/` |
| 5. Back End Unit Testing | Nov 30 | `phase5/` |
| 6. Integration and Delivery | Dec 7 | `phase6/` |

## Phase 1 layout
- `phase1/tests/data/` — accounts, games and collection files every test starts from
- `phase1/tests/<command>/<command>_NN_input.txt` — what the user types
- `phase1/tests/<command>/<command>_NN_output.txt` — expected terminal output
- `phase1/tests/<command>/<command>_NN_transactions.txt` — expected daily transaction file
- `phase1/outputs/` — actual results from each test run, by date
- `phase1/docs/` — test case table, test plan, GenAI disclosure

## Phase 2 layout
- `phase2/src/` — Front End source (C++17), one `.h`/`.cpp` pair per class, plus `Constants.h` and `main.cpp`
- `phase2/Makefile` — builds `phase2/frontend`
- `phase2/data/` — sample `users.txt`, `games.txt` and `collection.txt` for trying it by hand
- `phase2/docs/` — design document, UML diagrams (`uml_diagrams/`), GenAI disclosure and the script that exports it

## Phase 3 layout
- `phase3/run_tests.sh` — builds the Front End, runs every test, then checks the results
- `phase3/check_outputs.sh` — compares a run's actual outputs with the expected ones
- `phase3/tests/inputs/<test>.inp` — what the user types
- `phase3/tests/expected/<test>.out` / `<test>.etf` — expected terminal output / daily transaction file
- `phase3/tests/data/` — starting files for every test (`data/search/` for the search tests)
- `phase3/outputs/<date>_<time>/` — actual outputs, `report.txt` and `failures.txt` for each run
- `phase3/docs/phase3_report.md` — failure log and instructions (PDF version alongside), plus `genai_disclosure.md`

## Phase 5 layout
- `phase5/2026 CSCI3060U_phase5.docx.pdf` — the Phase 5 assignment handout
- `phase5/backend/` — Back End source with the Phase 5 fixes (copied from `phase4/backend`), plus `sample_input/` and `sample_output/` used by the `main` tests
- `phase5/tests/test_<module>.py` — pytest unit tests, one class per method, giving statement coverage of every method
- `phase5/tests/test_transaction_file_read_paths.py` — path coverage tests for `TransactionFile.read` (paths P01–P14, X1, X2)
- `phase5/tests/conftest.py` — shared fixtures and transaction-line builders
- `phase5/pytest.ini` — pytest settings (puts `backend/` on the import path)
- `phase5/docs/run1/`, `phase5/docs/run2/` — pytest output, JUnit XML and coverage for Run 1 (original Phase 4 code, 12 failures) and Run 2 (fixed code, all 89 pass, 100% statement and branch coverage)
- `phase5/docs/fixes.diff` — the four fixes (F1–F4) against `phase4/backend`
- `phase5/docs/Phase 5 Test Report.pdf` / `.docx` — test report (source `phase5_report.md`), plus the PyCharm screenshot and `genai_disclosure_phase5.md`

## Running the Phase 5 tests
```bash
cd phase5
pip install pytest coverage
python3 -m pytest -v                                        # all tests
python3 -m coverage run --branch --source=backend -m pytest && python3 -m coverage report -m
```
In PyCharm, open the `phase5` folder, mark `backend/` as a Sources Root, set the default test runner
to pytest, then right-click `tests` → *Run 'pytest in tests'*.

## Phase 6 layout
- `phase6/frontend/` — Front End C source (from Phase 4, with the Account Manager update), plus its requirements tests in `frontend_transaction_tests/`
- `phase6/backend/` — Back End source (final Phase 5 version, plus the Phase 6 integration fixes D1 and D2)
- `phase6/daily.sh` — one day: runs the Front End once per session, merges the Daily Transaction Files, runs the Back End
- `phase6/weekly.sh` — five days: runs `daily.sh` per day, each day starting from the previous day's files
- `phase6/data/initial/` — day 1 accounts, available games and games collection files
- `phase6/sessions/day1` … `day5/` — the session inputs (one file per Front End session)
- `phase6/runs/final_week/dayN/` — each day's session inputs, Front End logs, transaction files, merged file, Back End log and new data files
- `phase6/runs/first_run_before_fixes/` — the first week, before the integration fixes (evidence for the defect report)
- `phase6/tests/` — Back End unit tests and Phase 6 integration tests (pytest)
- `phase6/docs/` — integration defect report, user guide and assumptions (`phase6_report.md` and PDF), GenAI disclosure

## Running Phase 6
```bash
cd phase6
./weekly.sh                                   # five days, results in runs/week_<date_time>/
./daily.sh sessions/day1 data/initial runs/my_day1   # one day (add -i to type one extra session yourself)
python3 -m pytest -v                          # Back End + integration tests
./frontend/frontend_transaction_tests/scripts/run_tests_and_comparison.sh   # Front End tests
```

## Building and running the Front End
```bash
cd phase2
make                  # builds ./frontend
./frontend data/users.txt data/games.txt data/collection.txt transout.atf   # type commands; Ctrl+D to end
```
The four arguments are the current user accounts file, the available games file, the game
collection file and the daily transaction file. The first three are read at every login and never
changed; the transaction file is appended to at each logout.

Commands: `login`, `logout`, `create`, `delete`, `sell`, `buy`, `refund`, `addcredit`, `list`, `listaccounts`, `search`.

## Running the tests
```bash
cd phase3
./run_tests.sh            # all tests
./run_tests.sh sell       # one command's tests
./check_outputs.sh        # re-check the latest run
```
