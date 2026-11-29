"""Statement-coverage unit tests for file_format.py (BackEndInputError, FileFormat)."""

import pytest

from conftest import write_file
from file_format import BackEndInputError, FileFormat


class TestBackEndInputErrorInit:
    """BackEndInputError.__init__ (1 statement block, no branches)."""

    def test_be1_stores_description_and_file_path(self):
        """BE-1: description and file path are kept and the message is the description."""
        error = BackEndInputError("Fatal: bad thing in", "accounts.txt")
        assert error.description == "Fatal: bad thing in"
        assert error.file_path == "accounts.txt"
        assert str(error) == "Fatal: bad thing in"


class TestSplitFields:
    """FileFormat.split_fields (loop over widths)."""

    def test_sf1_cuts_and_trims_each_field(self):
        """SF-1: a 28-character account line is cut into three trimmed fields."""
        line = "admin01         AA 000500.00"
        assert FileFormat.split_fields(line, [15, 2, 9]) == ["admin01", "AA", "000500.00"]

    def test_sf2_short_line_gives_empty_trailing_fields(self):
        """SF-2: a bare END line gives empty strings for the missing fields."""
        assert FileFormat.split_fields("END", [15, 2, 9]) == ["END", "", ""]


class TestLineWidth:
    """FileFormat.line_width (single expression)."""

    def test_lw1_counts_one_separator_between_fields(self):
        """LW-1: 15 + 2 + 9 plus two separators is 28."""
        assert FileFormat.line_width([15, 2, 9]) == 28


class TestPadText:
    """FileFormat.pad_text (single expression)."""

    def test_pt1_short_text_is_padded(self):
        """PT-1: short text is padded on the right to the width."""
        assert FileFormat.pad_text("AA", 5) == "AA   "

    def test_pt2_long_text_is_cut(self):
        """PT-2: text longer than the width is cut to the width."""
        assert FileFormat.pad_text("abcdefgh", 3) == "abc"


class TestFormatMoney:
    """FileFormat.format_money (single expression)."""

    def test_fm1_zero_padded_two_decimals(self):
        """FM-1: 110.0 in a 9-wide field is 000110.00."""
        assert FileFormat.format_money(110.0, 9) == "000110.00"

    def test_fm2_price_field(self):
        """FM-2: 19.99 in a 6-wide price field is 019.99."""
        assert FileFormat.format_money(19.99, 6) == "019.99"


class TestParseMoney:
    """FileFormat.parse_money (try / except)."""

    def test_pm1_valid_number(self):
        """PM-1: a valid money field is converted (try path)."""
        assert FileFormat.parse_money("000110.50", "f.txt") == 110.5

    def test_pm2_invalid_number_raises(self):
        """PM-2: a non-number raises BackEndInputError naming the file (except path)."""
        with pytest.raises(BackEndInputError) as raised:
            FileFormat.parse_money("12x.00", "f.txt")
        assert raised.value.file_path == "f.txt"
        assert "invalid money field" in raised.value.description


class TestReadLines:
    """FileFormat.read_lines (try / except)."""

    def test_rl1_reads_lines_without_endings(self, tmp_path):
        """RL-1: an existing file is returned as a list of lines (try path)."""
        path = write_file(tmp_path / "f.txt", ["one", "two"])
        assert FileFormat.read_lines(path) == ["one", "two"]

    def test_rl2_missing_file_raises(self, tmp_path):
        """RL-2: a missing file raises BackEndInputError (except path)."""
        missing = str(tmp_path / "nope.txt")
        with pytest.raises(BackEndInputError) as raised:
            FileFormat.read_lines(missing)
        assert raised.value.file_path == missing
        assert "cannot open" in raised.value.description


class TestReadRecordLines:
    """FileFormat.read_record_lines (loop with early return, then raise)."""

    def test_rr1_stops_at_padded_end_line(self, tmp_path):
        """RR-1: lines before a space-padded END line are returned (return inside loop)."""
        path = write_file(tmp_path / "a.txt",
                          ["admin01         AA 000500.00", "END" + " " * 25, "junk after END"])
        assert FileFormat.read_record_lines(path) == ["admin01         AA 000500.00"]

    def test_rr2_bare_end_line(self, tmp_path):
        """RR-2: a bare END line is also accepted."""
        path = write_file(tmp_path / "a.txt", ["x", "END"])
        assert FileFormat.read_record_lines(path) == ["x"]

    def test_rr3_end_line_with_empty_money_field(self, tmp_path):
        """RR-3: an END line that still has a zero money field (seen in Phase 3 data) is accepted."""
        path = write_file(tmp_path / "a.txt", ["x", "END                000000.00"])
        assert FileFormat.read_record_lines(path) == ["x"]

    def test_rr4_missing_end_raises(self, tmp_path):
        """RR-4: no END line raises BackEndInputError (loop ends, raise statement)."""
        path = write_file(tmp_path / "a.txt", ["x", "y"])
        with pytest.raises(BackEndInputError) as raised:
            FileFormat.read_record_lines(path)
        assert "missing END" in raised.value.description

    def test_rr5_game_name_starting_with_end_is_a_record(self, tmp_path):
        """RR-5 (F9): a game called "END Zone" is a record, not the END marker."""
        game = "END Zone                   seller01        010.00"
        path = write_file(tmp_path / "g.txt", [game, "END" + " " * 46])
        assert FileFormat.read_record_lines(path) == [game]


class TestWriteRecordLines:
    """FileFormat.write_record_lines (loop, then END line)."""

    def test_wr1_writes_lines_then_padded_end(self, tmp_path):
        """WR-1: every line is written, then END padded to the line width."""
        path = str(tmp_path / "out.txt")
        FileFormat.write_record_lines(path, ["abc  ", "def  "], 5)
        assert open(path).read() == "abc  \ndef  \nEND  \n"

    def test_wr2_no_records_writes_only_end(self, tmp_path):
        """WR-2: an empty list still writes the END line."""
        path = str(tmp_path / "out.txt")
        FileFormat.write_record_lines(path, [], 5)
        assert open(path).read() == "END  \n"
