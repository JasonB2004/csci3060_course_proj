---
title: "CSCI 3060U Phase 6: Integration and Delivery"
subtitle: "Integration Defect Report, User Guide and Assumptions. Group 35: Jason Badwal, Emma Zhu"
---

# 1. Overview

Phase 6 combines Front End C (the C++ front end we picked in Phase 4) with our Python Back End from Phase 5 into one working Digital Games Distribution System. The two programs stay separate and only share text files:

- `scripts/daily.sh` runs one day. The Front End runs once per transaction session. Each run reads the previous day's accounts, games and collection files and writes its own Daily Transaction File. The script joins these into the Merged Daily Transaction File and adds the empty session (a single `00` line) that the requirements put at the end. The Back End then reads the merged file and writes the next day's files.
- `scripts/weekly.sh` runs `daily.sh` five times. Day 1 starts from `data/day0/`, and every later day starts from the files the previous day's Back End wrote. Each day has its own set of sessions (`sessions/day1/` to `sessions/day5/`, 23 sessions in total).

The Front End source is a copy of `phase4/frontend/frontend_code` and was not changed in this phase. The Back End is the Phase 5 version (fixes F1 to F4) plus three new fixes for problems the Weekly run found (section 3). We added ten Front End tests for the account manager (AM) requirement change and fifteen Back End regression tests. All tests pass: 101 Front End tests (200 of 200 output checks) and 104 Back End tests with 100% statement and branch coverage (section 4).

Folder layout (`phase6/`):

| Path | Contents |
|---|---|
| `frontend/frontend_code/` | Front End C source (`*.cpp`, `*.h`) |
| `frontend/frontend_transaction_tests/` | Front End test inputs, expected outputs, fixtures and scripts |
| `backend/` | Back End source (`*.py`) and the Phase 4 sample day |
| `tests/`, `pytest.ini` | Back End pytest unit tests |
| `scripts/` | `daily.sh`, `weekly.sh`, `check_files.py` |
| `data/day0/` | starting accounts, games and collection files |
| `sessions/dayN/session_NN.txt` | Front End input for every session; `sessions/expected_flow.md` gives the expected result of each day |
| `runs/final/` | the submitted Weekly run; `runs/week1/` is the first run, before the fixes |
| `docs/` | this report, test results, GenAI disclosure |

# 2. User guide

## 2.1 Requirements

You need a Unix shell (Linux, macOS or WSL) with `bash`, `g++` with C++17 support, and Python 3.9 or newer. The Back End uses only the standard library. You need `pytest` only for the Back End unit tests, and `coverage` only for the coverage report. Run every command below from the `phase6/` folder.

## 2.2 Running the Weekly script

```bash
scripts/weekly.sh my_week
```

This builds the Front End if needed and runs five days. Everything goes into `runs/my_week/`. If no name is given, the folder is named after the date and time, and an existing folder is never overwritten. When it finishes it prints a summary line per day: sessions run, accounts, games for sale, owned games and Back End errors. To check the format of every output file:

```bash
python3 scripts/check_files.py runs/my_week/day*
```

## 2.3 Running the Daily script

```bash
scripts/daily.sh <sessions_dir> <in_dir> <out_dir>
scripts/daily.sh sessions/day1 data/day0 runs/test/day1        # example
scripts/daily.sh -i sessions/day1 data/day0 runs/test/day1     # plus one session typed at the keyboard
```

| Argument | Meaning |
|---|---|
| `sessions_dir` | folder of `session_*.txt` files. Each file is the keyboard input for one Front End session (login ... logout), and they run in file name order |
| `in_dir` | folder with yesterday's `accounts.txt`, `games.txt` and `collection.txt` |
| `out_dir` | created if needed. Gets the files below |
| `-i` | after the session files, run one more session typed by hand. End it with `logout`, then Ctrl+D |

| Output in `out_dir` | What it is |
|---|---|
| `transactions/session_NN.txt` | Daily Transaction File written by each Front End session |
| `terminal/session_NN.out` | what each Front End session printed |
| `merged_transactions.txt` | Merged Daily Transaction File given to the Back End |
| `backend.log` | Back End terminal output (failed constraint log) |
| `accounts.txt`, `games.txt`, `collection.txt` | new Current User Accounts, Available Games and Game Collection files |

Because the new files have the same names as the input files, one day's `out_dir` can be the next day's `in_dir`, which is how `weekly.sh` chains the days. The script stops with an error if an input file is missing or there are no session files. It also stops if the Back End exits with an error or doesn't write all three files.

## 2.4 Running the Front End by hand

```bash
cd frontend/frontend_code
g++ -std=c++17 -o distribution-system *.cpp
./distribution-system ../../data/day0/accounts.txt ../../data/day0/games.txt \
                      ../../data/day0/collection.txt my_transactions.txt
```

Type one command per line (`login`, `logout`, `create`, `delete`, `sell`, `buy`, `refund`, `addcredit`, `list`, `listaccounts`, `search`) and answer the prompts. The program ends at end of input (Ctrl+D). Accepted transactions are written to the last file named on the command line. The starting data has these users: `admin01` (AA), `acctmgr01` (AM), `alice` and `carol` (FS), `bob` (BS) and `sam` (SS).

## 2.5 Running the Back End by hand

```bash
python3 backend/main.py <merged_transactions> <old_accounts> <old_games> <old_collection> \
                        <new_accounts> <new_games> <new_collection>
```

Failed constraints are printed as `ERROR: Constraint: ... <transaction line>` and processing continues. A malformed input file stops the program with a fatal `ERROR:` line and exit status 1.

## 2.6 Running the tests

```bash
frontend/frontend_transaction_tests/scripts/run_tests.sh my_run        # Front End: run every test
frontend/frontend_transaction_tests/scripts/compare_outputs.sh my_run  # compare with expected output
python3 -m pytest -v                                                   # Back End unit tests
python3 -m coverage run --branch --source=backend -m pytest && python3 -m coverage report -m
```

# 3. Integration defect report

We wrote down the expected result of every day by hand before running anything (`sessions/expected_flow.md`). The sessions include four cases we expected to be risky when several Front End sessions run on the same day, because each session reads only the previous night's files:

- probe A: the same user's credit changed in two sessions
- probe B: the same buyer buying the same game in two sessions
- probe C: two sessions selling games with the same name
- a user deleted in one session who is still active in a later one

The first Weekly run (`runs/week1/`) used the Phase 5 Back End unchanged. Day 1 matched exactly. Probes A, B and C all produced wrong files, and `check_files.py` also flagged the duplicate rows. The deleted-user case worked: the Back End logged the transactions and skipped them.

| ID | Found in | Problem | Cause | What we did | Tests |
|---|--------|--------------------|--------------------|-------------------------|------|
| D1 | week1 day 2, sessions 01 and 02; day 4, session 03 | Credit added in one session wiped out credit changes made by earlier sessions the same day. dave ended day 2 with 80.00 instead of 280.00 (the admin's 200.00 was lost). On day 4, bob was charged 12.50 for a purchase the Back End had rejected. | Front End C writes the user's available credit after the addcredit on the `06` line, as the requirements' file format says. That total is based on the balance the session read at startup. The Back End set the balance to this total, so it overwrote changes from earlier sessions that day, and it also kept charges the Back End had rejected. | Fixed in `backend/transaction_processor.py`. For each session the Back End keeps the balances that session's Front End sees: the start-of-day balance, changed by the session's own `01`/`04`/`05`/`06` lines. The amount added is the `06` total minus that view, and it is added to the real balance. A result over 999,999.99 is logged and skipped. New methods: `front_end_credit`, `track_front_end_view`. | IT-01 to IT-12 |
| D2 | week1 day 2, sessions 04 and 05 | bob bought Celeste in two sessions on the same day. He was charged twice, alice was paid twice, and the collection file got a duplicate Celeste/bob row (kept on days 2 to 5). | The Front End checks ownership against the previous night's collection file only, so the second session could not see the first purchase. The Back End had no ownership check. | Fixed: `apply_buy` now rejects a purchase when the buyer already owns the game and logs `ERROR: Constraint: buyer already owns this game ...`. | IT-13 |
| D3 | week1 day 3, sessions 02 and 03 | carol and dave both listed "Dead Cells" on the same day, so the games file had two games with the same name (days 3 to 5). Game names must be unique. | Each Front End session checks names against the previous night's games file and its own new sales only. The Back End had no check. | Fixed: `apply_sell` now rejects a game whose name is already for sale and logs `ERROR: Constraint: game name already exists ...`. | IT-14, IT-15 |
| D4 | week1 and final, day 3, session 01 | After the refund to bob for Celeste, Celeste is still in bob's collection the next day. Front End C asks for the game name and removes the game from bob's collection, but only for that session. | The `05` refund line in the requirements has fields for the buyer, the seller and the amount, but none for the game. The Back End can't tell which game was refunded. | Not changed. Adding a field would break the file format the requirements define. Refund is treated as a credit transfer only (assumption 6). | none |

After the fixes we ran both test suites again (section 4) and repeated the Weekly run as `runs/final/`. Every day of that run matches `sessions/expected_flow.md` and passes `check_files.py`. The Back End logged four errors, all of them expected:

| Day | Back End error (from `backend.log`) | Why it's expected |
|----|--------------------------------------------|--------------------------|
| 2 | `Constraint: buyer already owns this game` (Celeste, bob) | probe B, second purchase |
| 3 | `Constraint: game name already exists` (Dead Cells, dave) | probe C, second listing |
| 4 | `Constraint: user sam does not exist` (sell Hades III) | sam was deleted in session 01 |
| 4 | `Constraint: user sam does not exist` (bob buys Stardew Valley from sam) | sam was deleted in session 01 |

The account manager requirement change caused no integration problems. Front End C already had it, and the ten new Front End tests passed the first time they ran.

# 4. Requirement change tests and final test results

## 4.1 Account manager (AM) tests

During Phase 4 the client added a new user type, the account manager (AM). It has admin privileges, except that it can't buy or sell games and can't create or delete admin (AA) accounts. Front End C implements this, but its test suite had no AM tests, so we added an AM user (`acctmgr1`, 500.00) to the test fixtures and a new test group, `frontend_transactions/accountmanager/`. We wrote the expected outputs from these rules before running the tests. Adding the user changed the expected output of the two existing `listaccounts` tests that print every account, and we updated those two by hand.

| Test | Input | Expected result |
|---|---|---|
| am_login | log in as acctmgr1, log out | welcome message shows account-manager; `00` line with type AM |
| am_buy_rejected | buy | "account-manager accounts cannot buy games"; no `04` line |
| am_sell_rejected | sell | "account-manager accounts cannot sell games"; no `03` line |
| am_create_admin_rejected | create newadmin61 as admin | "account managers cannot create admins"; no `01` line |
| am_create_fs_successful | create newfs61 as full-standard | user created; `01 newfs61 FS` |
| am_delete_admin_rejected | delete admidle1 (AA) | "account managers cannot delete admins"; no `02` line |
| am_delete_nonadmin_successful | delete fullstd02 (FS) | user deleted; `02 fullstd02 FS` |
| am_addcredit_other_user | add 40.00 to buystduser1 | asks for the username like an admin; `06 buystduser1 BS 000040.00` |
| am_refund_successful | refund 10.00 from sellstduser1 to buystduser1 | refund done; `05` line |
| am_listaccounts | listaccounts | every account listed, including acctmgr1 AM 500.00 |

The Back End already had tests for the AM rules from Phase 5 (TP-07, TP-10, TP-12, TP-15). In the Weekly run, `acctmgr01` has sessions on days 1, 2, 4 and 5, and the Front End stopped its `create admin`, `buy` and `delete admin` attempts.

## 4.2 Final results

| Suite | Result | Saved output |
|---|---|---|
| Front End (`run_tests.sh final`, `compare_outputs.sh final`) | 101 tests, 200 of 200 checks passed (terminal output and transaction file per test) | `docs/test_results/frontend_summary.txt` |
| Back End (`pytest`) | 104 passed (89 from Phase 5, 15 new in `tests/test_integration_fixes.py`) | `docs/test_results/backend_pytest.txt` |
| Back End coverage | 100% statement and 100% branch coverage on every module | `docs/test_results/backend_coverage.txt` |
| Weekly run (`runs/final/`) | all five days match `sessions/expected_flow.md`; `check_files.py` reports every file OK | `runs/final/` |

# 5. Assumptions

These cover behaviour the client did not clarify. None of them contradicts the requirements, the phase handouts or the account manager clarification.

1. Every transaction session is a separate run of the Front End, and it reads the previous day's three files when it starts. A change made in one session, such as a new user or added credit, is not visible to other sessions on the same day until the Back End has run.
2. So a user created today can't log in until the next day, and nobody can buy a game listed today until the next day either.
3. The credit field on a `06` (addcredit) line is the user's available credit after the credit was added, as the requirements' file format says ("CCCCCCCCC is the available credit"). The Back End works out the amount added from it (D1).
4. The Merged Daily Transaction File ends with an empty session: one `00` line with a blank username and user type and zero credit. `daily.sh` adds it after the last session.
5. Sessions in a day are merged and processed in file name order (`session_01`, `session_02`, ...).
6. A refund moves credit from the seller to the buyer only. The game stays in the buyer's collection, because the `05` line has no game name (D4).
7. Games are digital copies. Buying a game does not remove it from the Available Games File, and any number of users can buy it.
8. Deleting a user removes the account and the user's games for sale, including games listed earlier the same day (day 5). Games the deleted user owns stay in the collection file, since the requirements only say to cancel the games for sale and remove the account.
9. The Back End logs and skips, as failed constraints, any transaction that names a user deleted earlier the same day, a second purchase of a game the buyer already owns, and a second game with a name already for sale. Processing continues after each one.
10. An account manager has admin privileges but can't buy or sell games, and can't create or delete AA accounts. The Back End checks these rules again with the user type from each session's closing `00` line.
11. No account can hold more than 999,999.99 credit.
12. Available Games File lines are 49 characters, as in the requirements' format line and Front End C (the requirements' constraint text says 42).
13. Every session ends with `logout`, so every session's Daily Transaction File ends with a `00` line.

# 6. Weekly run summary (`runs/final/`)

| Day | Sessions | Changes to accounts | Changes to games for sale | Changes to collection |
|---|---|---|---|---|
| 1 | 4 | dave (FS), erin (SS) and frank (BS) created; bob +100.00 then −15.00; alice −12.50; sam +27.50 | Hades II (alice) added | Hollow Knight to bob, Stardew Valley to alice |
| 2 | 6 | dave +200.00 +100.00 −20.00 = 280.00; bob −20.00; alice +40.00; carol +25.00; frank deleted by acctmgr01 | Terraria (erin) added | Celeste to dave and to bob (second Celeste purchase rejected) |
| 3 | 4 | refund of 20.00 from alice to bob; erin +500.00 +9.99; carol −9.99; dave −30.00; alice +30.00 | Dead Cells (carol) and Hollow Knight Silksong (sam) added; dave's Dead Cells rejected | Terraria to carol, Hades II to dave |
| 4 | 4 | sam deleted; bob +100.00 (rejected buy not charged); gina (SS) created; dave +30.00 | sam's three games removed; sam's later sale rejected | none |
| 5 | 5 | alice −24.99; carol +24.99 +9.99; erin +50.00 −9.99; gina deleted; bob +75.00; henry (AA) created | Hollow Knight (gina) added, then removed when gina was deleted | Dead Cells to alice |

Accounts after day 5: admin01 1000.00, acctmgr01 500.00, alice 212.51, bob 410.00, carol 349.99, dave 280.00, erin 550.00, henry 0.00.

# Appendix A. Session inputs and merged file for one Daily run (day 2)

We picked day 2 of `runs/final/` because it is the busiest day. Its six sessions include probes A and B and an account manager session, and three of their transactions get rejected. Below are the inputs (`sessions/day2/session_01.txt` to `session_06.txt`) and the merged file (`runs/final/day2/merged_transactions.txt`), copied exactly.

**session_01.txt** (admin01)
```
login
admin01
addcredit
200.00
dave
logout
```

**session_02.txt** (dave)
```
login
dave
addcredit
100.00
buy
Celeste
alice
logout
```

**session_03.txt** (erin)
```
login
erin
sell
Hollow Knight
sell
Terraria
9.99
logout
```

**session_04.txt** (bob)
```
login
bob
buy
Celeste
alice
logout
```

**session_05.txt** (bob)
```
login
bob
buy
Celeste
alice
logout
```

**session_06.txt** (acctmgr01)
```
login
acctmgr01
delete
frank
delete
admin01
addcredit
25.00
carol
logout
```

**merged_transactions.txt**
```
06 dave            FS 000200.00
00 admin01         AA 001000.00
06 dave            FS 000100.00
04 Celeste                    alice           dave            020.00
00 dave            FS 000080.00
03 Terraria                   erin            009.99
00 erin            SS 000000.00
04 Celeste                    alice           bob             020.00
00 bob             BS 000215.00
04 Celeste                    alice           bob             020.00
00 bob             BS 000215.00
02 frank           BS 000000.00
06 carol           FS 000325.00
00 acctmgr01       AM 000500.00
00                    000000.00
```

The rejected transactions (erin selling Hollow Knight, acctmgr01 deleting admin01) were stopped by the Front End and never reached the file. The second Celeste purchase was written by session 05 and rejected by the Back End (D2).

# Appendix B. Output files after each Daily run

The new files for day N (1 to 5) are in `runs/final/dayN/`: `accounts.txt` is the Current User Accounts File, `games.txt` the Available Games File and `collection.txt` the Game Collection File. The starting files are in `runs/final/day0/`. `Group35_Phase6_RunFiles.zip` has the same fifteen files under the names `dayN_accounts.txt`, `dayN_games.txt` and `dayN_collection.txt`.
