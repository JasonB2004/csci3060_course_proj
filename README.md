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

## Phase 6 layout
- `phase6/2026 CSCI3060U_phase6.docx.pdf`: the Phase 6 assignment handout
- `phase6/frontend/`: Front End C (copied from `phase4/frontend`), plus the new account manager tests in `frontend_transaction_tests/frontend_transactions/accountmanager/`
- `phase6/backend/`: Back End from Phase 5, plus integration fixes D1 to D3; `phase6/tests/` + `pytest.ini` hold its unit tests (104, 100% statement and branch coverage)
- `phase6/scripts/daily.sh`, `weekly.sh`: run one day / five days (Front End per session, then merge, then Back End); `check_files.py` checks the output file formats
- `phase6/data/day0/`: starting files; `phase6/sessions/day1..day5/`: Front End input per session; `sessions/expected_flow.md`: expected result of each day
- `phase6/runs/final/`: the submitted Weekly run; `runs/week1/` is the run before the integration fixes
- `phase6/docs/`: integration report (source `phase6_report.md`, built by `build_report.sh`), saved test results, GenAI disclosure

## Running Phase 6
```bash
cd phase6
scripts/weekly.sh my_week                          # five days into runs/my_week/
scripts/daily.sh sessions/day1 data/day0 out/day1  # one day
python3 -m pytest -v                               # Back End tests
```

## Running the Phase 5 tests
```bash
cd phase5
pip install pytest coverage
python3 -m pytest -v                                        # all tests
python3 -m coverage run --branch --source=backend -m pytest && python3 -m coverage report -m
```
In PyCharm, open the `phase5` folder, mark `backend/` as a Sources Root, set the default test runner
to pytest, then right-click `tests` → *Run 'pytest in tests'*.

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
