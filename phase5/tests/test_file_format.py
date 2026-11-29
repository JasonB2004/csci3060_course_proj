"""Statement coverage for file_format.py (BackEndInputError and every FileFormat helper)."""

import pytest

from file_format import BackEndInputError, FileFormat


class TestBackEndInputErrorInit:
    """Method: BackEndInputError.__init__ (statement coverage)."""

    def test_ff_01_stores_description_and_path(self):
        """FF-01: description and file path are stored and the message is the description."""
        error = BackEndInputError("Fatal: bad thing in", "accounts.txt")
        assert error.description == "Fatal: bad thing in"
        assert error.file_path == "accounts.txt"
        assert str(error) == "Fatal: bad thing in"


class TestSplitFields:
    """Method: FileFormat.split_fields (statement coverage: loop body runs)."""

    def test_ff_02_cuts_and_trims_each_field(self):
        """FF-02: a 28-char accounts line splits into its three trimmed fields."""
        line = "admin01         AA 000500.00"
        assert FileFormat.split_fields(line, [15, 2, 9]) == ["admin01", "AA", "000500.00"]

    def test_ff_03_no_widths_returns_empty_list(self):
        """FF-03: with no widths the loop never runs and an empty list comes back."""
        assert FileFormat.split_fields("anything", []) == []


class TestLineWidth:
    """Method: FileFormat.line_width (statement coverage)."""

    def test_ff_04_counts_separators(self):
        """FF-04: 15+2+9 plus two separators is 28."""
        assert FileFormat.line_width([15, 2, 9]) == 28


class TestPadText:
    """Method: FileFormat.pad_text (statement coverage)."""

    def test_ff_05_pads_short_text(self):
        """FF-05: short text is left-justified to the width."""
        assert FileFormat.pad_text("END", 6) == "END   "

    def test_ff_06_truncates_long_text(self):
        """FF-06: text longer than the width is cut to the width."""
        assert FileFormat.pad_text("abcdefgh", 4) == "abcd"


class TestFormatMoney:
    """Method: FileFormat.format_money (statement coverage)."""

    def test_ff_07_zero_pads_two_decimals(self):
        """FF-07: 110 is written as 000110.00 in a 9-wide field."""
        assert FileFormat.format_money(110.0, 9) == "000110.00"

    def test_ff_08_price_field(self):
        """FF-08: a price fits the 6-wide game field."""
        assert FileFormat.format_money(19.99, 6) == "019.99"


class TestParseMoney:
    """Method: FileFormat.parse_money (statement coverage: try and except)."""

    def test_ff_09_valid_number(self):
        """FF-09: a zero-padded field converts to a float."""
        assert FileFormat.parse_money("000110.00", "f.txt") == 110.0

    def test_ff_10_invalid_number_raises_fatal(self):
        """FF-10: a non-number raises BackEndInputError naming the file."""
        with pytest.raises(BackEndInputError) as info:
            FileFormat.parse_money("12x.00", "f.txt")
        assert info.value.file_path == "f.txt"
        assert "invalid money field" in info.value.description


class TestReadLines:
    """Method: FileFormat.read_lines (statement coverage: try and except)."""

    def test_ff_11_reads_lines_without_endings(self, write_file):
        """FF-11: lines come back with the newline characters removed."""
        path = write_file("in.txt", "a\nb\n")
        assert FileFormat.read_lines(path) == ["a", "b"]

    def test_ff_12_missing_file_raises_fatal(self, tmp_path):
        """FF-12: an unopenable file raises BackEndInputError naming the file."""
        path = str(tmp_path / "nope.txt")
        with pytest.raises(BackEndInputError) as info:
            FileFormat.read_lines(path)
        assert info.value.file_path == path


class TestReadRecordLines:
    """Method: FileFormat.read_record_lines (statement coverage: early return and raise)."""

    def test_ff_13_stops_at_padded_end(self, write_file):
        """FF-13: lines before a space-padded END line are returned."""
        path = write_file("acc.txt", "admin01         AA 000500.00\nEND                         \n")
        assert FileFormat.read_record_lines(path) == ["admin01         AA 000500.00"]

    def test_ff_14_missing_end_raises_fatal(self, write_file):
        """FF-14: a file with no END line raises BackEndInputError."""
        path = write_file("acc.txt", "admin01         AA 000500.00\n")
        with pytest.raises(BackEndInputError) as info:
            FileFormat.read_record_lines(path)
        assert "missing END" in info.value.description


class TestWriteRecordLines:
    """Method: FileFormat.write_record_lines (statement coverage: loop body runs)."""

    def test_ff_15_writes_records_then_padded_end(self, tmp_path):
        """FF-15: each record is written on its own line, then END padded to the line width."""
        path = tmp_path / "out.txt"
        FileFormat.write_record_lines(str(path), ["rec1", "rec2"], 6)
        assert path.read_text() == "rec1\nrec2\nEND   \n"
