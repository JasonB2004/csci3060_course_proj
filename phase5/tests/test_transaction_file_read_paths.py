"""PATH COVERAGE: TransactionFile.read (data_files.py).

This is the method chosen for full path coverage. Its control flow:

    N1  sessions = []; session_transactions = []
    N2  for line in FileFormat.read_lines(...)      loop decision (or read_lines raises -> X1)
    N3      if not line.strip():                    decision D1
    N4          continue                            -> back to N2
    N5      transaction = self.parse_transaction(line)   (may raise -> X2)
            session_transactions.append(transaction)
    N6      if transaction.code == "00":            decision D2
    N7          sessions.append(Session(...)); session_transactions = []
    N8  [after loop] if session_transactions: raise  decision D3 (added in the Run 1 fix)
    N9  return sessions

Each loop iteration takes exactly one of three routes through the body:
    A = blank line        N2-N3-N4
    B = non-00 line       N2-N3-N5-N6
    C = 00 line           N2-N3-N5-N6-N7
The loop is bounded at 0, 1 and 2 iterations, and every combination of
A/B/C is covered for 1 and 2 iterations (1 + 3 + 9 = 13 paths). Two more
tests cover the exception exits X1 and X2, and one covers a longer run
(many iterations). That's 16 tests in total.
"""

import pytest

from data_files import TransactionFile
from file_format import BackEndInputError
from conftest import sell_line, user_line

BLANK = "   "
NON_00 = sell_line("Portal", "admin01", 25)
END_00 = user_line("00", "admin01", "AA", 500)
LINE_FOR = {"A": BLANK, "B": NON_00, "C": END_00}


def read_text(write_file, lines):
    """Write lines to a merged transaction file and read it back."""
    text = "".join(line + "\n" for line in lines)
    return TransactionFile(write_file("merged.txt", text)).read()


def codes(sessions):
    """Summarise sessions as a list of code lists, e.g. [["03", "00"]]."""
    return [[t.code for t in session.transactions] for session in sessions]


# Paths whose last real (non-blank) line is a 00, or that have no real line,
# return normally. Expected session layout for each.
NORMAL_PATHS = [
    ("P01", "", []),                         # 0 iterations: N1-N2-N8-N9
    ("P02", "A", []),                        # 1 iteration
    ("P04", "C", [["00"]]),
    ("P05", "AA", []),                       # 2 iterations
    ("P07", "AC", [["00"]]),
    ("P10", "CA", [["00"]]),
    ("P12", "CC", [["00"], ["00"]]),
    ("P09", "BC", [["03", "00"]]),
]

# Paths that end with a non-00 line still open: the merged file is missing
# its closing 00, which the spec counts as bad input (fatal error).
OPEN_SESSION_PATHS = [
    ("P03", "B"),                            # 1 iteration
    ("P06", "AB"),                           # 2 iterations
    ("P08", "BA"),
    ("P11", "BB"),
    ("P13", "CB"),
]


class TestTransactionFileReadPaths:
    """Method: TransactionFile.read (PATH COVERAGE)."""

    @pytest.mark.parametrize("path_id, routes, expected",
                             NORMAL_PATHS, ids=[p[0] for p in NORMAL_PATHS])
    def test_normal_paths(self, write_file, path_id, routes, expected):
        """P01, P02, P04, P05, P07, P09, P10, P12: sessions are closed by each 00 line."""
        sessions = read_text(write_file, [LINE_FOR[r] for r in routes])
        assert codes(sessions) == expected
        for session in sessions:
            assert session.actor_type == "AA"

    @pytest.mark.parametrize("path_id, routes",
                             OPEN_SESSION_PATHS, ids=[p[0] for p in OPEN_SESSION_PATHS])
    def test_unclosed_session_paths(self, write_file, path_id, routes):
        """P03, P06, P08, P11, P13: transactions after the last 00 are bad input -> fatal error."""
        with pytest.raises(BackEndInputError) as info:
            read_text(write_file, [LINE_FOR[r] for r in routes])
        assert info.value.file_path.endswith("merged.txt")

    def test_p14_many_iterations(self, write_file):
        """P14: a longer file (A B C B B C C) groups lines into three sessions."""
        sessions = read_text(write_file, [BLANK, NON_00, END_00, NON_00, NON_00, END_00, END_00])
        assert codes(sessions) == [["03", "00"], ["03", "03", "00"], ["00"]]

    def test_x1_missing_file(self, tmp_path):
        """X1: read_lines raises before the loop starts (file cannot be opened)."""
        with pytest.raises(BackEndInputError):
            TransactionFile(str(tmp_path / "missing.txt")).read()

    def test_x2_unknown_code_in_loop(self, write_file):
        """X2: parse_transaction raises inside the loop (unknown code)."""
        with pytest.raises(BackEndInputError):
            read_text(write_file, [END_00, "09 junk"])
