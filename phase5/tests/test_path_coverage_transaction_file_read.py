"""PATH-COVERAGE unit tests for TransactionFile.read (data_files.py).

This is the one method chosen for full path coverage. Its code:

    sessions = []
    session_transactions = []
    for line in FileFormat.read_lines(self.file_path):          # D1: loop again?
        if not line.strip():                                     # D2: blank line?
            continue
        transaction = self.parse_transaction(line)
        session_transactions.append(transaction)
        if transaction.code == FileFormat.END_OF_SESSION_CODE:   # D3: 00 line?
            sessions.append(Session(session_transactions))
            session_transactions = []
    if session_transactions:                                     # D4: lines left over?
        raise BackEndInputError(...)
    return sessions

One pass of the loop body takes one of three paths:
    A = blank line          (D2 true: continue)
    B = transaction line    (D2 false, D3 false)
    C = 00 line             (D2 false, D3 true: session closed)

The loop is tested with 0, 1 and 2 passes (every combination of A/B/C). After the
loop, D4 is true exactly when the last non-blank line was a B, so each path below
ends either in "return" (R) or "raise" (X). P14 is the exception path out of
parse_transaction itself (unknown code).

Statement coverage alone needs only two of these tests (e.g. P10 + P3).
"""

import pytest

from conftest import sell_line, user_line, write_file
from data_files import TransactionFile
from file_format import BackEndInputError

BLANK = "   "                                          # path A
SELL = sell_line("Portal", "admin01", 25.0)            # path B
END_ADMIN = user_line("00", "admin01", "AA", 500.0)    # path C
END_MANAGER = user_line("00", "manager01", "AM", 100.0)


def read(tmp_path, lines):
    return TransactionFile(write_file(tmp_path / "merged.txt", lines)).read()


def assert_raises_leftover(tmp_path, lines):
    with pytest.raises(BackEndInputError) as raised:
        read(tmp_path, lines)
    assert "after the last end of session" in raised.value.description


class TestTransactionFileReadPathCoverage:
    """PATH COVERAGE: TransactionFile.read."""

    # ----- 0 passes of the loop -----

    def test_p01_empty_file(self, tmp_path):
        """P1 (loop 0x, D4 false -> R): an empty file gives no sessions."""
        assert read(tmp_path, []) == []

    # ----- 1 pass -----

    def test_p02_one_blank_line(self, tmp_path):
        """P2 (A, D4 false -> R): a single blank line is skipped; no sessions."""
        assert read(tmp_path, [BLANK]) == []

    def test_p03_one_transaction_no_00(self, tmp_path):
        """P3 (B, D4 true -> X): a transaction with no closing 00 is a fatal error."""
        assert_raises_leftover(tmp_path, [SELL])

    def test_p04_one_00_line(self, tmp_path):
        """P4 (C, D4 false -> R): a lone 00 line is one session with one transaction."""
        sessions = read(tmp_path, [END_ADMIN])
        assert len(sessions) == 1
        assert [t.code for t in sessions[0].transactions] == ["00"]
        assert sessions[0].actor_type == "AA"

    # ----- 2 passes -----

    def test_p05_blank_blank(self, tmp_path):
        """P5 (A A -> R): two blank lines give no sessions."""
        assert read(tmp_path, [BLANK, ""]) == []

    def test_p06_blank_then_transaction(self, tmp_path):
        """P6 (A B -> X): blank then an unclosed transaction is a fatal error."""
        assert_raises_leftover(tmp_path, [BLANK, SELL])

    def test_p07_blank_then_00(self, tmp_path):
        """P7 (A C -> R): the blank line is skipped, the 00 line is one session."""
        sessions = read(tmp_path, [BLANK, END_ADMIN])
        assert [[t.code for t in s.transactions] for s in sessions] == [["00"]]

    def test_p08_transaction_then_blank(self, tmp_path):
        """P8 (B A -> X): a trailing blank line doesn't close the session."""
        assert_raises_leftover(tmp_path, [SELL, BLANK])

    def test_p09_two_transactions_no_00(self, tmp_path):
        """P9 (B B -> X): two unclosed transactions are a fatal error."""
        assert_raises_leftover(tmp_path, [SELL, SELL])

    def test_p10_transaction_then_00(self, tmp_path):
        """P10 (B C -> R): one session holding the 03 and its closing 00."""
        sessions = read(tmp_path, [SELL, END_ADMIN])
        assert len(sessions) == 1
        assert [t.code for t in sessions[0].transactions] == ["03", "00"]
        assert sessions[0].transactions[0].game_name == "Portal"

    def test_p11_00_then_blank(self, tmp_path):
        """P11 (C A -> R): a blank line after the last 00 is ignored."""
        sessions = read(tmp_path, [END_ADMIN, BLANK])
        assert len(sessions) == 1

    def test_p12_00_then_transaction(self, tmp_path):
        """P12 (C B -> X): a transaction after the last 00 is a fatal error, not dropped (F7)."""
        assert_raises_leftover(tmp_path, [END_ADMIN, SELL])

    def test_p13_two_00_lines(self, tmp_path):
        """P13 (C C -> R): two 00 lines make two sessions, each with its own actor type."""
        sessions = read(tmp_path, [END_MANAGER, END_ADMIN])
        assert [s.actor_type for s in sessions] == ["AM", "AA"]
        assert [len(s.transactions) for s in sessions] == [1, 1]

    # ----- exception out of the loop body -----

    def test_p14_unknown_code_stops_reading(self, tmp_path):
        """P14 (parse_transaction raises): an unknown code stops the read with a fatal error."""
        with pytest.raises(BackEndInputError) as raised:
            read(tmp_path, ["07 garbage", END_ADMIN])
        assert "unknown transaction code" in raised.value.description
