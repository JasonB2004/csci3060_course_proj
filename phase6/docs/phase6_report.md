# CSCI3060U Phase 6: Integration — Defect Report, User Guide and Assumptions

**Group 35:** Jason Badwal, Emma Zhu

The Digital Games Distribution System now runs day to day: the new Front End (Front End C, in C++,
chosen in Phase 4 and updated for the Account Manager requirement change) runs once per transaction
session, a Daily script merges the sessions' Daily Transaction Files, and our Back End (Python,
final Phase 5 version) applies them overnight. A Weekly script runs five days, each day starting
from the files the previous day wrote.

| Deliverable | Where |
|---|---|
| (1) Front End, Back End, Daily and Weekly scripts | `phase6/frontend/`, `phase6/backend/`, `phase6/daily.sh`, `phase6/weekly.sh` |
| (2) Session inputs for one Daily run | `phase6/runs/final_week/day2/sessions/` (5 sessions, also in `phase6/sessions/day2/`) |
| (3) Merged Daily Transaction File, same run | `phase6/runs/final_week/day2/merged_transactions.atf` |
| (4) Accounts, Available Games and Games Collection files after each day | `phase6/runs/final_week/day1/` … `day5/` (`accounts.txt`, `games.txt`, `collection.txt`) |
| (5) Integration defect report | Section 1 below |
| (6) User guide | Section 2 below |
| (7) Assumptions | Section 3 below |

## 1. Integration defect report

We ran the full week once before changing anything (`phase6/runs/first_run_before_fixes/`) and
checked every day's accounts, games and collection files against values worked out by hand. These
are the new problems the integrated system showed, and what we did about each one. The fixed
system's run is `phase6/runs/final_week/`.

| ID | Problem found while integrating | Where we saw it | Cause | What we did |
|---|---|---|---|---|
| D1 | **Credit lost or created when two sessions on the same day change one user's credit.** Bob bought Hades for $25 in one session (100 → 75), then the admin added $100 to bob in a later session: bob ended the day with $200 instead of $175, so the game was free. On day 2 the admin added $50 to dave and dave added $30 himself: dave ended with $30 instead of $80. | Day 1 and day 2 `accounts.txt` of the first run (bob 200.00, dave 30.00) | Every Front End session starts from yesterday's accounts file and cannot see other sessions. Front End C writes a user's **new total, as its own session saw it**, on the `06` line, and the Back End **set** the balance to that number, wiping out every other change made to that user that day. This also explains Phase 5's known limitation F3 (a buy the Back End rejected still cost the buyer). | Back End (`transaction_processor.py`): for each session it now tracks the balances that session's Front End saw (yesterday's balance, plus the session's own creates, buys, refunds and add-credits) and adds only *new total − that balance*. The transaction file format and the Front End are unchanged. 7 new unit tests (`test_phase6_integration.py`, `TestCreditAcrossSessions`). After the fix: bob 175.00, dave 80.00. |
| D2 | **Two games with the same name for sale.** On day 2 sam put "Hollow Knight" up for sale, and in another session alice did too; both were added, breaking the rule that all games have unique names. | Day 2 `games.txt` of the first run (two "Hollow Knight" lines, they stayed all week) | Each Front End only checks names against yesterday's games file, so it can't see a game another session sells that day. Our final Phase 5 Back End had no name check. | Back End: a sell whose game name is already for sale is rejected with `ERROR: Constraint: a game with that name is already for sale <line>` (first one wins). New unit test `TestUniqueGameNames`. After the fix only sam's copy is for sale and the day 2 Back End log shows the rejection. |
| D3 | **Session inputs read as commands.** 4 × `ERROR: Unknown command.` in the day 2 Front End logs. | `day2/frontend_logs/session_03.log` and `session_04.log` | Our session files for sam (`buy`) and dave (`sell`) gave a game name and price/seller after the command, but Front End C refuses a forbidden command before prompting, so those lines were read as commands. Not a program defect. | Corrected the two session input files so each forbidden command is followed by the next real command. The final run has no "Unknown command" errors. |

Also checked and found working, with no change needed: the Front End reads every file the Back End
writes (including the padded `END` lines); users created on one day log in the next; games sold on
one day are bought the next; refunds move credit; deleting a user removes the account and their
games for sale, and the next day the Front End rejects that user and that seller; Account Manager
limits hold (cannot create or delete admins, cannot buy or sell); the merged file always ends with
an empty session. All 180 Front End requirements tests (including the Account Manager ones) and all
105 Back End and integration tests pass on the final code.

## 2. User guide

### What you need

A Unix shell (macOS or Linux; on Windows use WSL or Git Bash), `g++` with C++17, and `python3`.
To run the automated tests: `pip install pytest`.

### Layout

| Path | What it is |
|---|---|
| `frontend/` | Front End C source (`*.cpp`, `*.h`); the scripts build `frontend/distribution-system` from it |
| `backend/` | Back End source (`main.py` and its modules) |
| `daily.sh` | Runs one day: every session through the Front End, merge, Back End |
| `weekly.sh` | Runs `daily.sh` five times, each day starting from the previous day's files |
| `data/initial/` | Starting `accounts.txt`, `games.txt`, `collection.txt` for day 1 |
| `sessions/day1` … `day5/` | One text file per Front End session: exactly what the user types, one entry per line |
| `runs/<run_name>/dayN/` | Everything a day produced (see below) |
| `tests/` | Back End unit tests (Phase 5) and Phase 6 integration tests (pytest) |
| `frontend/frontend_transaction_tests/` | Front End requirements tests from Phases 1–4 |

### Run a week

```bash
cd phase6
./weekly.sh                # results in runs/week_<date_time>/
./weekly.sh my_week        # results in runs/my_week/
```

### Run one day

```bash
./daily.sh <sessions_dir> <input_data_dir> <output_dir>
./daily.sh sessions/day1 data/initial runs/test_day1
./daily.sh -i sessions/day1 data/initial runs/test_day1   # adds one more session you type yourself (end with Ctrl-D)
```

The input folder must hold `accounts.txt`, `games.txt` and `collection.txt`; any day's output folder
can be used as the next day's input folder. The output folder must not exist yet.

### What a day's folder holds

| File | Contents |
|---|---|
| `sessions/session_NN.txt` | the session inputs that were run |
| `frontend_logs/session_NN.log` | everything the Front End printed in that session |
| `transactions/session_NN.atf` | that session's Daily Transaction File |
| `merged_transactions.atf` | all sessions' files in order, plus the closing empty session (`00` line) |
| `backend_log.txt` | the Back End's failed-constraint log (empty when nothing failed) |
| `accounts.txt`, `games.txt`, `collection.txt` | the new Current User Accounts, Available Games and Games Collection files |

### Run each program by hand

```bash
g++ -std=c++17 -o frontend/distribution-system frontend/*.cpp
./frontend/distribution-system data/initial/accounts.txt data/initial/games.txt data/initial/collection.txt my_session.atf
#   then type: login, a username, commands ...; logout; Ctrl-D to quit
python3 backend/main.py merged.atf old_accounts.txt old_games.txt old_collection.txt new_accounts.txt new_games.txt new_collection.txt
```

### Run the tests

```bash
cd phase6
python3 -m pytest -v                                                   # 105 Back End + integration tests
./frontend/frontend_transaction_tests/scripts/run_tests_and_comparison.sh   # 180 Front End tests
```

The integration tests run the real `weekly.sh` in a scratch copy and check the merged file, the
fixed-width file formats, and the balances, users and games after each day against hand-worked values.

### The week in `sessions/`

| Day | Sessions |
|---|---|
| 1 | bob buys Hades; admin creates carol and dave and adds $100 to bob; alice buys Stardew Valley and sells Portal; the account manager creates eve (AM), is refused creating an admin, and adds $50 to sam |
| 2 | admin adds $50 to dave; carol (created day 1) adds credit, buys Portal and sells Terraria; sam sells Hollow Knight and is refused a buy; dave adds $30 and is refused a sell; alice also sells a "Hollow Knight" (rejected by the Back End, D2) |
| 3 | bob buys Terraria and Hollow Knight (sold on day 2); eve deletes dave; alice searches and lists |
| 4 | admin refunds bob $14.99 for Hollow Knight from sam; the account manager deletes sam (his games go) and is refused deleting an admin; carol adds credit and buys Hades |
| 5 | alice sells Celeste Remastered and adds credit; bob is refused buying from sam (deleted) and rebuying Terraria; admin creates frank; dave (deleted) is refused login and carol logs in |

## 3. Assumptions (not clarified by the client)

1. **One Front End run per session.** Each session reads the start-of-day files, so changes made in
   one session (new users, new games, credit) are seen by other sessions only the next day. A user
   created today cannot log in until tomorrow; a game put up for sale today can be bought tomorrow.
2. **End of the merged file.** The Daily script adds the closing "empty" session the requirements
   describe: one `00` line with a blank username and type and `000000.00` credit.
3. **The `06` amount** is the user's new available credit as that session's Front End saw it (Front
   End C's reading of "CCCCCCCCC is the available credit"). The Back End adds the difference from the
   balance that session saw (D1), so credit added in several sessions on one day all counts.
4. **Games stay for sale after a purchase.** They are digital copies, so many users can buy the
   same game from the same seller.
5. **Refund moves credit only.** The `05` line has no game name, so the game stays in the buyer's
   Games Collection File.
6. **Unique game names across the day.** If two sessions sell games with the same name, the first
   one in the merged file is kept and the later one is rejected and logged (D2).
7. **Deleting a user** removes the account and every game they had for sale. Games they already sold
   stay in buyers' collections, and their remaining credit is discarded.
8. **Account Manager** (client update): admin privileges except it cannot buy, sell, or create or
   delete admin accounts; checked by both the Front End and the Back End.
9. **The Games Collection File is carried from day to day** along with the accounts and available
   games files, since the Front End and Back End both read it.
10. **Back End fatal error.** If the Back End stops on a malformed input file, the Daily script stops
    and writes no new files for that day, and the Weekly script stops the week.
