---
title: "CSCI 3060U Phase 5: Back End Unit Testing"
subtitle: "Group 35: Jason Badwal, Emma Zhu"
---

# 1. Overview

This phase is white-box unit testing of the Phase 4 Back End, which is written in Python and built against Front End C. We tested every method in the five Back End modules (`records.py`, `file_format.py`, `data_files.py`, `transaction_processor.py`, `main.py`) for statement coverage. We picked one method, `TransactionFile.read`, for full path coverage.

The suite has 89 pytest tests spread over 42 test classes: one per method, plus one for the script entry point. Each class docstring names the method under test and the kind of coverage it gives, and each test docstring starts with the test ID used in the tables below.

We ran the suite twice:

- Run 1 used the Back End exactly as it was submitted for Phase 4 (87 tests at that point). 75 passed and 12 failed. The 12 failures come from four separate faults, which are listed in section 5.
- Run 2 came after the fixes. It added two tests for the new helper method `find_user`, which the fixes introduced. All 89 tests passed.

Coverage.py reports 100% statement coverage and 100% branch coverage on every Back End module in both runs (section 6). After the fixes, the Phase 4 sample day (`backend/sample_input/`) still produces output files identical to `backend/sample_output/`.

# 2. How to run the tests

The tests live in `phase5/tests/`. The code under test is the copy in `phase5/backend/`, and `pytest.ini` puts that folder on the import path.

In PyCharm, open the `phase5` folder as the project. Set the Python interpreter to one with pytest installed, and set *Settings → Tools → Python Integrated Tools → Default test runner* to pytest. Mark `backend/` as a Sources Root, then right-click `tests/` and choose *Run 'pytest in tests'*.

From the command line (same results):

```bash
cd phase5
python3 -m pytest -v                                   # run every test
python3 -m coverage run --branch --source=backend -m pytest
python3 -m coverage report -m                           # statement + branch coverage
```

The raw output of both runs is in `docs/run1/` and `docs/run2/`. Each folder holds `pytest_output.txt`, `junit.xml` and `coverage.txt`.

![Run 2 in PyCharm 2026.3: the `pytest in tests` run configuration, 89 tests passed. The path coverage tests for `TransactionFile.read` (P01 to P14, X1, X2) are expanded.](pycharm_run2_results.png){width=100%}

# 3. Statement coverage test cases

We worked through each method's statements and branches and wrote the smallest set of cases that runs every statement. A branch that only fires on an error got its own case: the `except` in `parse_money` and `read_lines`, the missing-END raise in `read_record_lines`, and every constraint check in the `apply_*` methods. Straight-line methods such as the `__init__` constructors and `apply_end_of_session` need one case each. The `TransactionFile.read` cases are in section 4.

Expected results come from the project specification and the constraints table in the Phase 4 design document, so a test fails whenever the code disagrees with them.

| Test ID | Method | Case tested and expected result | pytest test |
|---|---|---|---|
| REC-01 | User.__init__ | all three fields are stored as given. | `test_rec_01_stores_fields` |
| REC-02 | Game.__init__ | name, seller and price are stored as given. | `test_rec_02_stores_fields` |
| REC-03 | CollectionEntry.__init__ | game name and owner are stored as given. | `test_rec_03_stores_fields` |
| REC-04 | Transaction.__init__ | code and line are stored; every other field starts empty. | `test_rec_04_code_line_and_empty_defaults` |
| REC-05 | Session.__init__ | actor_type is taken from the last (00) line of the session. | `test_rec_05_actor_type_from_closing_00` |
| FF-01 | BackEndInputError.__init__ | description and file path are stored and the message is the description. | `test_ff_01_stores_description_and_path` |
| FF-02 | FileFormat.split_fields | a 28-char accounts line splits into its three trimmed fields. | `test_ff_02_cuts_and_trims_each_field` |
| FF-03 | FileFormat.split_fields | with no widths the loop never runs and an empty list comes back. | `test_ff_03_no_widths_returns_empty_list` |
| FF-04 | FileFormat.line_width | 15+2+9 plus two separators is 28. | `test_ff_04_counts_separators` |
| FF-05 | FileFormat.pad_text | short text is left-justified to the width. | `test_ff_05_pads_short_text` |
| FF-06 | FileFormat.pad_text | text longer than the width is cut to the width. | `test_ff_06_truncates_long_text` |
| FF-07 | FileFormat.format_money | 110 is written as 000110.00 in a 9-wide field. | `test_ff_07_zero_pads_two_decimals` |
| FF-08 | FileFormat.format_money | a price fits the 6-wide game field. | `test_ff_08_price_field` |
| FF-09 | FileFormat.parse_money | a zero-padded field converts to a float. | `test_ff_09_valid_number` |
| FF-10 | FileFormat.parse_money | a non-number raises BackEndInputError naming the file. | `test_ff_10_invalid_number_raises_fatal` |
| FF-11 | FileFormat.read_lines | lines come back with the newline characters removed. | `test_ff_11_reads_lines_without_endings` |
| FF-12 | FileFormat.read_lines | an unopenable file raises BackEndInputError naming the file. | `test_ff_12_missing_file_raises_fatal` |
| FF-13 | FileFormat.read_record_lines | lines before a space-padded END line are returned. | `test_ff_13_stops_at_padded_end` |
| FF-14 | FileFormat.read_record_lines | a file with no END line raises BackEndInputError. | `test_ff_14_missing_end_raises_fatal` |
| FF-15 | FileFormat.write_record_lines | each record is written on its own line, then END padded to the line width. | `test_ff_15_writes_records_then_padded_end` |
| DF-01 | UserAccountsFile.__init__ | the file path is stored. | `test_df_01_stores_path` |
| DF-02 | UserAccountsFile.read | each line becomes a User keyed by username. | `test_df_02_reads_every_account` |
| DF-03 | UserAccountsFile.read | a non-numeric credit field stops the read with a fatal error. | `test_df_03_bad_credit_is_fatal` |
| DF-04 | UserAccountsFile.write | accounts are written in the 28-char layout followed by a padded END. | `test_df_04_writes_fixed_width_lines` |
| DF-05 | AvailableGamesFile.__init__ | the file path is stored. | `test_df_05_stores_path` |
| DF-06 | AvailableGamesFile.read | each line becomes a Game, in file order. | `test_df_06_reads_every_game` |
| DF-07 | AvailableGamesFile.write | games are written in the 49-char layout followed by a padded END. | `test_df_07_writes_fixed_width_lines` |
| DF-08 | GameCollectionFile.__init__ | the file path is stored. | `test_df_08_stores_path` |
| DF-09 | GameCollectionFile.read | each line becomes a CollectionEntry, in file order. | `test_df_09_reads_every_entry` |
| DF-10 | GameCollectionFile.write | entries are written in the 42-char layout followed by a padded END. | `test_df_10_writes_fixed_width_lines` |
| DF-11 | TransactionFile.__init__ | the file path is stored. | `test_df_11_stores_path` |
| DF-12 | TransactionFile.parse_transaction | a 01 line fills username, user_type and amount. | `test_df_12_user_line_code` |
| DF-13 | TransactionFile.parse_transaction | a 05 line fills buyer, seller and amount. | `test_df_13_refund_line` |
| DF-14 | TransactionFile.parse_transaction | a 03 line fills game_name, seller and amount. | `test_df_14_sell_line` |
| DF-15 | TransactionFile.parse_transaction | a 04 line fills game_name, seller, buyer and amount. | `test_df_15_buy_line` |
| DF-16 | TransactionFile.parse_transaction | a code outside 00-06 raises BackEndInputError naming the file. | `test_df_16_unknown_code_is_fatal` |
| DF-17 | TransactionFile.parse_transaction | the original line is kept for error messages. | `test_df_17_keeps_original_line` |
| TP-01 | TransactionProcessor.__init__ | data is stored, actor_type starts empty, every code 00-06 has a handler. | `test_tp_01_stores_data_and_dispatch_table` |
| TP-02 | TransactionProcessor.process_sessions | two sessions are applied in order (create, then add credit to the new user). | `test_tp_02_processes_every_session_in_order` |
| TP-03 | TransactionProcessor.process_session | actor_type comes from the session and its transactions are applied. | `test_tp_03_sets_actor_and_applies_each_transaction` |
| TP-04 | TransactionProcessor.apply | a 06 transaction is routed to apply_add_credit. | `test_tp_04_dispatches_by_code` |
| TP-05 | TransactionProcessor.apply_end_of_session | a 00 line changes no data and prints nothing. | `test_tp_05_changes_nothing` |
| TP-06 | TransactionProcessor.apply_create | creating an existing username is logged and skipped. | `test_tp_06_duplicate_username_rejected` |
| TP-07 | TransactionProcessor.apply_create | an AM actor creating an AA user is logged and skipped. | `test_tp_07_account_manager_cannot_create_admin` |
| TP-08 | TransactionProcessor.apply_create | a new username is added with its type and starting credit. | `test_tp_08_new_user_added` |
| TP-09 | TransactionProcessor.apply_delete | deleting a user who does not exist is logged and skipped. | `test_tp_09_missing_user_rejected` |
| TP-10 | TransactionProcessor.apply_delete | an AM actor deleting an AA user is logged and skipped. | `test_tp_10_account_manager_cannot_delete_admin` |
| TP-11 | TransactionProcessor.apply_delete | the user and every game they were selling are removed. | `test_tp_11_user_and_their_games_removed` |
| TP-12 | TransactionProcessor.apply_sell | an AM seller is logged and skipped. | `test_tp_12_account_manager_cannot_sell` |
| TP-13 | TransactionProcessor.apply_sell | the game is added to the available games. | `test_tp_13_game_added` |
| TP-14 | TransactionProcessor.apply_sell | a seller who no longer exists (deleted earlier today) is logged, not a crash. | `test_tp_14_missing_seller_logged_not_crash` |
| TP-15 | TransactionProcessor.apply_buy | an AM buyer is logged and skipped; no money moves. | `test_tp_15_account_manager_cannot_buy` |
| TP-16 | TransactionProcessor.apply_buy | a buyer without enough credit is logged; no game is added. | `test_tp_16_cannot_afford_rejected` |
| TP-17 | TransactionProcessor.apply_buy | the price moves buyer -&gt; seller and the game joins the buyer's collection. | `test_tp_17_purchase_moves_money_and_adds_game` |
| TP-18 | TransactionProcessor.apply_buy | buying from a seller deleted in an earlier session is logged, not a crash. | `test_tp_18_seller_deleted_earlier_logged_not_crash` |
| TP-19 | TransactionProcessor.apply_buy | a buyer who no longer exists is logged, not a crash. | `test_tp_19_missing_buyer_logged_not_crash` |
| TP-20 | TransactionProcessor.apply_refund | the refund amount moves from seller to buyer. | `test_tp_20_refund_moves_money_seller_to_buyer` |
| TP-21 | TransactionProcessor.apply_refund | a refund that would make the seller negative is logged; no money moves. | `test_tp_21_seller_cannot_afford_rejected` |
| TP-22 | TransactionProcessor.apply_refund | a refund naming a user who no longer exists is logged, not a crash. | `test_tp_22_missing_user_logged_not_crash` |
| TP-23 | TransactionProcessor.apply_add_credit | the 06 amount is the user's new total (Front End C), so it replaces the balance. | `test_tp_23_sets_new_total` |
| TP-24 | TransactionProcessor.apply_add_credit | adding credit to a user who no longer exists is logged, not a crash. | `test_tp_24_missing_user_logged_not_crash` |
| TP-25 | TransactionProcessor.transfer_credit | money moves and True is returned. | `test_tp_25_transfer_succeeds` |
| TP-26 | TransactionProcessor.transfer_credit | payer short of funds -&gt; nothing moves, False returned, error names the payer. | `test_tp_26_insufficient_credit_rejected` |
| TP-27 | TransactionProcessor.transfer_credit | spending the whole balance leaves exactly zero (boundary). | `test_tp_27_exact_balance_allowed` |
| TP-28 | TransactionProcessor.transfer_credit | $0.30 pays $0.10 then $0.20; the second payment must not be rejected. | `test_tp_28_cents_add_up_exactly` |
| TP-29 | TransactionProcessor.transfer_credit | a payment that would push the payee past $999,999.99 is logged and skipped (it would not fit the 9-character credit field). | `test_tp_29_payee_over_maximum_credit_rejected` |
| TP-30 | TransactionProcessor.report_failure | the message is 'ERROR: &lt;description&gt; &lt;transaction line&gt;'. | `test_tp_30_prints_error_with_transaction_line` |
| TP-31 | TransactionProcessor.find_user | an existing user is returned and nothing is printed. | `test_tp_31_existing_user_returned` |
| TP-32 | TransactionProcessor.find_user | a missing user returns None and logs 'user &lt;name&gt; does not exist'. | `test_tp_32_missing_user_logged` |
| MN-01 | main | fewer than 7 file arguments prints the usage line and exits with 1. | `test_mn_01_wrong_argument_count_prints_usage` |
| MN-02 | main | a missing input file prints 'ERROR: &lt;description&gt; &lt;file&gt;' and exits with 1. | `test_mn_02_fatal_input_error_stops` |
| MN-03 | main | the sample day produces the expected three output files. | `test_mn_03_full_run_matches_expected_output` |
| MN-04 | `main.py` `__main__` guard | running main.py as a script calls main() and writes the outputs. | `test_mn_04_runs_as_script` |

# 4. Path coverage: `TransactionFile.read` (PATH COVERAGE METHOD)

`TransactionFile.read` (`data_files.py`) reads the merged daily transaction file and groups its lines into sessions, closing a session at each `00` line. A `for` loop holds two decisions, and after the Run 1 fix there is one more decision after the loop. That makes it a good choice for path coverage: statement coverage on its own would need only about two tests, but the number of paths grows with every iteration.

The control-flow graph below includes the decision added by fix F1:

```
N1  sessions = []; session_transactions = []
N2  for line in FileFormat.read_lines(path):          loop decision  (X1: read_lines raises)
N3      if not line.strip():                          D1
N4          continue                                  -> N2
N5      transaction = self.parse_transaction(line)    (X2: unknown code raises)
        session_transactions.append(transaction)
N6      if transaction.code == "00":                  D2
N7          sessions.append(Session(...)); session_transactions = []
                                                      -> N2
N8  if session_transactions:                          D3 (added by fix F1)
        raise BackEndInputError(...)                  -> exit with fatal error
N9  return sessions
```

Each pass through the loop body takes one of three routes:

- A, a blank line: N2-N3-N4
- B, a transaction other than `00`: N2-N3-N5-N6
- C, a `00` line: N2-N3-N5-N6-N7

We bounded the loop at 0, 1 and 2 iterations (the zero, one, many rule) and covered every combination of routes at each bound: 1 + 3 + 9 = 13 paths. Three more tests cover a longer run and the two exception exits. After the fix, decision D3 has no free choice of its own. It is true exactly when the last non-blank line is a B, so the 13 loop paths already decide which way D3 goes.

| Path | Iterations | Routes | Node sequence | Input lines | Expected | Run 1 | Run 2 |
|---|---|---|---|---|---|---|---|
| P01 | 0 | none | N1-N2-N8-N9 | empty file | `[]` | Pass | Pass |
| P02 | 1 | A | N1-(A)-N8-N9 | blank | `[]` | Pass | Pass |
| P03 | 1 | B | N1-(B)-N8-raise | `03` | fatal error | **FAIL** | Pass |
| P04 | 1 | C | N1-(C)-N8-N9 | `00` | `[[00]]` | Pass | Pass |
| P05 | 2 | A A | N1-(A)(A)-N8-N9 | blank, blank | `[]` | Pass | Pass |
| P06 | 2 | A B | N1-(A)(B)-N8-raise | blank, `03` | fatal error | **FAIL** | Pass |
| P07 | 2 | A C | N1-(A)(C)-N8-N9 | blank, `00` | `[[00]]` | Pass | Pass |
| P08 | 2 | B A | N1-(B)(A)-N8-raise | `03`, blank | fatal error | **FAIL** | Pass |
| P09 | 2 | B C | N1-(B)(C)-N8-N9 | `03`, `00` | `[[03, 00]]` | Pass | Pass |
| P10 | 2 | C A | N1-(C)(A)-N8-N9 | `00`, blank | `[[00]]` | Pass | Pass |
| P11 | 2 | B B | N1-(B)(B)-N8-raise | `03`, `03` | fatal error | **FAIL** | Pass |
| P12 | 2 | C C | N1-(C)(C)-N8-N9 | `00`, `00` | `[[00], [00]]` | Pass | Pass |
| P13 | 2 | C B | N1-(C)(B)-N8-raise | `00`, `03` | fatal error | **FAIL** | Pass |
| P14 | 7 | A B C B B C C | many iterations | 7 lines | 3 sessions | Pass | Pass |
| X1 | 0 | none | N1-N2 raises | file missing | fatal error | Pass | Pass |
| X2 | 2 | C, then raise at N5 | N1-(C)-N2-N3-N5 raises | `00`, `09` | fatal error | Pass | Pass |

The tests are in `tests/test_transaction_file_read_paths.py`, class `TestTransactionFileReadPaths`. P01-P13 are parametrized, so each path shows up as its own test ID (`test_normal_paths[P04]`, `test_unclosed_session_paths[P11]` and so on).

# 5. Failures found

Run 1 had 12 failing tests, and they trace back to four faults. All four were fixed in `phase5/backend/`; the full diff against Phase 4 is in `docs/fixes.diff`.

::: {.failures}
| # | Failing tests | Code responsible | What went wrong | Fix |
|---|---|---|---|---|
| F1 | P03, P06, P08, P11, P13 | `TransactionFile.read` (`data_files.py`) | Transactions after the last `00` line were thrown away without any message. The spec says the merged file always ends with a `00` line and that the Back End must stop with a fatal error if it notices bad input. | After the loop, if `session_transactions` is not empty, raise `BackEndInputError("Fatal: transactions after the last 00 line in", file)`. `main()` already prints this as a fatal `ERROR:` line. |
| F2 | TP-14, TP-18, TP-19, TP-22, TP-24 | `apply_sell`, `apply_buy`, `apply_refund`, `apply_add_credit` (`transaction_processor.py`) | Each one looked users up with `self.users[name]`. When a user had been deleted in an earlier session the same day, the program crashed with a `KeyError` instead of logging a failed constraint. This was known issue E1 in the Phase 4 design document. | Added `find_user(username, transaction)`. It returns the user, or logs `ERROR: Constraint: user <name> does not exist <line>` and returns `None`. The four methods use it and skip the transaction on `None`. New tests TP-31 and TP-32 cover the helper. |
| F3 | TP-28 | `transfer_credit` (`transaction_processor.py`) | Balances are floats. A $0.30 balance that paid $0.10 was left holding 0.19999999999999998, so a following $0.20 payment was wrongly rejected as a negative balance. This was known issue E2 in the Phase 4 design document. | Both new balances are now rounded to the cent with `round(..., 2)` before the check, and the rounded values are stored. |
| F4 | TP-29 | `transfer_credit` (`transaction_processor.py`) | There was no upper limit on credit. A payment that took a seller past $999,999.99 produced a 10-character credit field, which breaks the 28-character layout of the accounts file that the Front End reads. The spec caps credit at 999,999. | Added `FileFormat.MAX_CREDIT = 999999.99`. `transfer_credit` now rejects a move that would put the payee over it, logging `ERROR: Constraint: <payee> would exceed the maximum credit <line>`. |
:::

# 6. Coverage

Measured with `coverage run --branch` over `backend/` (statement plus branch coverage). Every module is at 100% in both runs. Run 2 has more statements and branches because the fixes added code.

| Module | Run 1 statements | Run 1 branches | Run 2 statements | Run 2 branches | Missed |
|---|---|---|---|---|---|
| `records.py` | 28 | 0 | 28 | 0 | none |
| `file_format.py` | 66 | 8 | 67 | 8 | none |
| `data_files.py` | 79 | 20 | 81 | 22 | none |
| `transaction_processor.py` | 60 | 20 | 78 | 32 | none |
| `main.py` | 26 | 4 | 26 | 4 | none |
| **Total** | **259** | **52** | **280** | **66** | **100% / 100%** |

# 7. Table of results

The `TransactionFile.read` rows (P01 to P14, X1 and X2) are the path coverage set.

| Test ID | Method | Coverage | Run 1 | Run 2 |
|---|---|---|---|---|
| REC-01 | User.__init__ | Statement | Pass | Pass |
| REC-02 | Game.__init__ | Statement | Pass | Pass |
| REC-03 | CollectionEntry.__init__ | Statement | Pass | Pass |
| REC-04 | Transaction.__init__ | Statement | Pass | Pass |
| REC-05 | Session.__init__ | Statement | Pass | Pass |
| FF-01 | BackEndInputError.__init__ | Statement | Pass | Pass |
| FF-02 | FileFormat.split_fields | Statement | Pass | Pass |
| FF-03 | FileFormat.split_fields | Statement | Pass | Pass |
| FF-04 | FileFormat.line_width | Statement | Pass | Pass |
| FF-05 | FileFormat.pad_text | Statement | Pass | Pass |
| FF-06 | FileFormat.pad_text | Statement | Pass | Pass |
| FF-07 | FileFormat.format_money | Statement | Pass | Pass |
| FF-08 | FileFormat.format_money | Statement | Pass | Pass |
| FF-09 | FileFormat.parse_money | Statement | Pass | Pass |
| FF-10 | FileFormat.parse_money | Statement | Pass | Pass |
| FF-11 | FileFormat.read_lines | Statement | Pass | Pass |
| FF-12 | FileFormat.read_lines | Statement | Pass | Pass |
| FF-13 | FileFormat.read_record_lines | Statement | Pass | Pass |
| FF-14 | FileFormat.read_record_lines | Statement | Pass | Pass |
| FF-15 | FileFormat.write_record_lines | Statement | Pass | Pass |
| DF-01 | UserAccountsFile.__init__ | Statement | Pass | Pass |
| DF-02 | UserAccountsFile.read | Statement | Pass | Pass |
| DF-03 | UserAccountsFile.read | Statement | Pass | Pass |
| DF-04 | UserAccountsFile.write | Statement | Pass | Pass |
| DF-05 | AvailableGamesFile.__init__ | Statement | Pass | Pass |
| DF-06 | AvailableGamesFile.read | Statement | Pass | Pass |
| DF-07 | AvailableGamesFile.write | Statement | Pass | Pass |
| DF-08 | GameCollectionFile.__init__ | Statement | Pass | Pass |
| DF-09 | GameCollectionFile.read | Statement | Pass | Pass |
| DF-10 | GameCollectionFile.write | Statement | Pass | Pass |
| DF-11 | TransactionFile.__init__ | Statement | Pass | Pass |
| DF-12 | TransactionFile.parse_transaction | Statement | Pass | Pass |
| DF-13 | TransactionFile.parse_transaction | Statement | Pass | Pass |
| DF-14 | TransactionFile.parse_transaction | Statement | Pass | Pass |
| DF-15 | TransactionFile.parse_transaction | Statement | Pass | Pass |
| DF-16 | TransactionFile.parse_transaction | Statement | Pass | Pass |
| DF-17 | TransactionFile.parse_transaction | Statement | Pass | Pass |
| P01 | **TransactionFile.read** (PATH COVERAGE) | PATH COVERAGE | Pass | Pass |
| P02 | **TransactionFile.read** (PATH COVERAGE) | PATH COVERAGE | Pass | Pass |
| P04 | **TransactionFile.read** (PATH COVERAGE) | PATH COVERAGE | Pass | Pass |
| P05 | **TransactionFile.read** (PATH COVERAGE) | PATH COVERAGE | Pass | Pass |
| P07 | **TransactionFile.read** (PATH COVERAGE) | PATH COVERAGE | Pass | Pass |
| P09 | **TransactionFile.read** (PATH COVERAGE) | PATH COVERAGE | Pass | Pass |
| P10 | **TransactionFile.read** (PATH COVERAGE) | PATH COVERAGE | Pass | Pass |
| P12 | **TransactionFile.read** (PATH COVERAGE) | PATH COVERAGE | Pass | Pass |
| P03 | **TransactionFile.read** (PATH COVERAGE) | PATH COVERAGE | **FAIL** | Pass |
| P06 | **TransactionFile.read** (PATH COVERAGE) | PATH COVERAGE | **FAIL** | Pass |
| P08 | **TransactionFile.read** (PATH COVERAGE) | PATH COVERAGE | **FAIL** | Pass |
| P11 | **TransactionFile.read** (PATH COVERAGE) | PATH COVERAGE | **FAIL** | Pass |
| P13 | **TransactionFile.read** (PATH COVERAGE) | PATH COVERAGE | **FAIL** | Pass |
| P14 | **TransactionFile.read** (PATH COVERAGE) | PATH COVERAGE | Pass | Pass |
| X1 | **TransactionFile.read** (PATH COVERAGE) | PATH COVERAGE | Pass | Pass |
| X2 | **TransactionFile.read** (PATH COVERAGE) | PATH COVERAGE | Pass | Pass |
| TP-01 | TransactionProcessor.__init__ | Statement | Pass | Pass |
| TP-02 | TransactionProcessor.process_sessions | Statement | Pass | Pass |
| TP-03 | TransactionProcessor.process_session | Statement | Pass | Pass |
| TP-04 | TransactionProcessor.apply | Statement | Pass | Pass |
| TP-05 | TransactionProcessor.apply_end_of_session | Statement | Pass | Pass |
| TP-06 | TransactionProcessor.apply_create | Statement | Pass | Pass |
| TP-07 | TransactionProcessor.apply_create | Statement | Pass | Pass |
| TP-08 | TransactionProcessor.apply_create | Statement | Pass | Pass |
| TP-09 | TransactionProcessor.apply_delete | Statement | Pass | Pass |
| TP-10 | TransactionProcessor.apply_delete | Statement | Pass | Pass |
| TP-11 | TransactionProcessor.apply_delete | Statement | Pass | Pass |
| TP-12 | TransactionProcessor.apply_sell | Statement | Pass | Pass |
| TP-13 | TransactionProcessor.apply_sell | Statement | Pass | Pass |
| TP-14 | TransactionProcessor.apply_sell | Statement | **FAIL** | Pass |
| TP-15 | TransactionProcessor.apply_buy | Statement | Pass | Pass |
| TP-16 | TransactionProcessor.apply_buy | Statement | Pass | Pass |
| TP-17 | TransactionProcessor.apply_buy | Statement | Pass | Pass |
| TP-18 | TransactionProcessor.apply_buy | Statement | **FAIL** | Pass |
| TP-19 | TransactionProcessor.apply_buy | Statement | **FAIL** | Pass |
| TP-20 | TransactionProcessor.apply_refund | Statement | Pass | Pass |
| TP-21 | TransactionProcessor.apply_refund | Statement | Pass | Pass |
| TP-22 | TransactionProcessor.apply_refund | Statement | **FAIL** | Pass |
| TP-23 | TransactionProcessor.apply_add_credit | Statement | Pass | Pass |
| TP-24 | TransactionProcessor.apply_add_credit | Statement | **FAIL** | Pass |
| TP-25 | TransactionProcessor.transfer_credit | Statement | Pass | Pass |
| TP-26 | TransactionProcessor.transfer_credit | Statement | Pass | Pass |
| TP-27 | TransactionProcessor.transfer_credit | Statement | Pass | Pass |
| TP-28 | TransactionProcessor.transfer_credit | Statement | **FAIL** | Pass |
| TP-29 | TransactionProcessor.transfer_credit | Statement | **FAIL** | Pass |
| TP-30 | TransactionProcessor.report_failure | Statement | Pass | Pass |
| TP-31 | TransactionProcessor.find_user | Statement | not in Run 1 | Pass |
| TP-32 | TransactionProcessor.find_user | Statement | not in Run 1 | Pass |
| MN-01 | main | Statement | Pass | Pass |
| MN-02 | main | Statement | Pass | Pass |
| MN-03 | main | Statement | Pass | Pass |
| MN-04 | `main.py` `__main__` guard | Statement | Pass | Pass |
