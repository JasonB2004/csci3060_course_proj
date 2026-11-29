These are the steps of the Phase 5 process written as prompts, so a reader can follow the
workflow from the finished Phase 4 Back End to the Phase 5 hand-in. They were written after the
session. The prompts actually sent are in the log above.

1. **Plan.** "Phase 5 is Back End Unit Testing, due Nov 30 8pm. Read the handout and the Phase 4 back end in `phase4/backend/`, then plan: statement coverage for every method, path coverage for one. Don't write anything yet."
2. **Decide the setup.** "You build the tests, fixes and report in `phase5/` of the team repo; don't commit. Use `TransactionFile.read` for path coverage since it has a loop and two ifs."
3. **Copy the back end.** "Copy `phase4/backend/*.py` plus the sample input/output into `phase5/backend/`. Phase 4 stays untouched; fixes go only in the phase5 copy."
4. **Get the expected behaviour from the spec.** "Pull the Back End constraints, error format, merged-file rules and max credit from the project spec, and the constraints table from the Phase 4 design document. Base expected results on those, not on what the code does."
5. **Test setup.** "Make a `pytest.ini` that puts `backend/` on the path, and a `conftest.py` with fixtures (one user of each type, games, collection, temp files) and helpers that build Front End C fixed-width transaction lines."
6. **Statement coverage tests.** "Write one pytest class per method with a `Method: X (statement coverage)` docstring and a test ID in each test docstring. Cover every branch, including error branches and the `__main__` guard."
7. **Path coverage tests.** "Draw the control-flow graph for `TransactionFile.read`. Bound the loop at 0/1/2 iterations with blank / non-00 / 00 routes (13 paths), plus a many-iterations case and both exception exits (P01–P14, X1, X2)."
8. **Run 1 on the unmodified code.** "Run with branch coverage against the unchanged back end, save the output to `docs/run1/`, and list each failure with the code responsible." (87 tests, 12 failures, from 4 faults F1–F4.)
9. **Fix the bugs.** "Fix F1–F4 in `phase5/backend/` with small changes. Add a `find_user` helper with its own tests, and save the diff as `docs/fixes.diff`."
10. **Run 2 and regression check.** "Rerun with coverage into `docs/run2/`. Confirm 100% statement coverage, a labelled test class for every method, and unchanged sample-day output."
11. **Test report.** "Write the report: overview, how to run, test case table, path coverage section with the CFG and path table, failures table, coverage table, and a results table with Run 1 and Run 2 per test. Mark `TransactionFile.read` as the path coverage method."
12. **Humanize and format.** "/humanizer on the report. Basic doc, Times New Roman 12, no colour, bordered tables, DOCX and PDF."
13. **PyCharm run.** "Run the tests in PyCharm and take the screenshot." (89 passed; screenshot added to section 2 of the report.)
14. **Package.** "Build `Group35_Phase5_BackEnd.zip` with only the backend `.py` files, tests, `pytest.ini` and sample data. Check it from a fresh unzip, then copy the hand-ins to `canvas_submission/`."
15. **GenAI disclosure.** "Export the full prompt and response history for this phase."
