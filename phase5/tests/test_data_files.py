"""Statement coverage for data_files.py: the three data-file classes and
TransactionFile.__init__ / parse_transaction.

TransactionFile.read has its own path-coverage suite in
test_transaction_file_read_paths.py.
"""

import pytest

from data_files import AvailableGamesFile, GameCollectionFile, TransactionFile, UserAccountsFile
from file_format import BackEndInputError
from records import CollectionEntry, Game, User
from conftest import buy_line, refund_line, sell_line, user_line

ACCOUNTS_TEXT = ("admin01         AA 000500.00\n"
                 "seller01        SS 000020.00\n"
                 "END                         \n")
GAMES_TEXT = ("Celeste                    seller01        019.99\n"
              "END                                              \n")
COLLECTION_TEXT = ("Hades                      admin01        \n"
                   "END                                       \n")


class TestUserAccountsFileInit:
    """Method: UserAccountsFile.__init__ (statement coverage)."""

    def test_df_01_stores_path(self):
        """DF-01: the file path is stored."""
        assert UserAccountsFile("a.txt").file_path == "a.txt"


class TestUserAccountsFileRead:
    """Method: UserAccountsFile.read (statement coverage: loop body runs)."""

    def test_df_02_reads_every_account(self, write_file):
        """DF-02: each line becomes a User keyed by username."""
        users = UserAccountsFile(write_file("acc.txt", ACCOUNTS_TEXT)).read()
        assert list(users) == ["admin01", "seller01"]
        assert (users["seller01"].user_type, users["seller01"].credit) == ("SS", 20.0)

    def test_df_03_bad_credit_is_fatal(self, write_file):
        """DF-03: a non-numeric credit field stops the read with a fatal error."""
        path = write_file("acc.txt", "admin01         AA 00050O.00\nEND\n")
        with pytest.raises(BackEndInputError):
            UserAccountsFile(path).read()


class TestUserAccountsFileWrite:
    """Method: UserAccountsFile.write (statement coverage)."""

    def test_df_04_writes_fixed_width_lines(self, tmp_path):
        """DF-04: accounts are written in the 28-char layout followed by a padded END."""
        path = tmp_path / "out.txt"
        UserAccountsFile(str(path)).write({"admin01": User("admin01", "AA", 500.0),
                                           "seller01": User("seller01", "SS", 20.0)})
        assert path.read_text() == ACCOUNTS_TEXT


class TestAvailableGamesFileInit:
    """Method: AvailableGamesFile.__init__ (statement coverage)."""

    def test_df_05_stores_path(self):
        """DF-05: the file path is stored."""
        assert AvailableGamesFile("g.txt").file_path == "g.txt"


class TestAvailableGamesFileRead:
    """Method: AvailableGamesFile.read (statement coverage)."""

    def test_df_06_reads_every_game(self, write_file):
        """DF-06: each line becomes a Game, in file order."""
        games = AvailableGamesFile(write_file("g.txt", GAMES_TEXT)).read()
        assert [(g.name, g.seller, g.price) for g in games] == [("Celeste", "seller01", 19.99)]


class TestAvailableGamesFileWrite:
    """Method: AvailableGamesFile.write (statement coverage)."""

    def test_df_07_writes_fixed_width_lines(self, tmp_path):
        """DF-07: games are written in the 49-char layout followed by a padded END."""
        path = tmp_path / "out.txt"
        AvailableGamesFile(str(path)).write([Game("Celeste", "seller01", 19.99)])
        assert path.read_text() == GAMES_TEXT


class TestGameCollectionFileInit:
    """Method: GameCollectionFile.__init__ (statement coverage)."""

    def test_df_08_stores_path(self):
        """DF-08: the file path is stored."""
        assert GameCollectionFile("c.txt").file_path == "c.txt"


class TestGameCollectionFileRead:
    """Method: GameCollectionFile.read (statement coverage)."""

    def test_df_09_reads_every_entry(self, write_file):
        """DF-09: each line becomes a CollectionEntry, in file order."""
        entries = GameCollectionFile(write_file("c.txt", COLLECTION_TEXT)).read()
        assert [(e.game_name, e.owner) for e in entries] == [("Hades", "admin01")]


class TestGameCollectionFileWrite:
    """Method: GameCollectionFile.write (statement coverage)."""

    def test_df_10_writes_fixed_width_lines(self, tmp_path):
        """DF-10: entries are written in the 42-char layout followed by a padded END."""
        path = tmp_path / "out.txt"
        GameCollectionFile(str(path)).write([CollectionEntry("Hades", "admin01")])
        assert path.read_text() == COLLECTION_TEXT


class TestTransactionFileInit:
    """Method: TransactionFile.__init__ (statement coverage)."""

    def test_df_11_stores_path(self):
        """DF-11: the file path is stored."""
        assert TransactionFile("t.txt").file_path == "t.txt"


class TestParseTransaction:
    """Method: TransactionFile.parse_transaction (statement coverage: every branch body)."""

    parser = TransactionFile("merged.txt")

    def test_df_12_user_line_code(self):
        """DF-12: a 01 line fills username, user_type and amount."""
        txn = self.parser.parse_transaction(user_line("01", "newbie", "BS", 0))
        assert (txn.code, txn.username, txn.user_type, txn.amount) == ("01", "newbie", "BS", 0.0)

    def test_df_13_refund_line(self):
        """DF-13: a 05 line fills buyer, seller and amount."""
        txn = self.parser.parse_transaction(refund_line("fulluser", "seller01", 10))
        assert (txn.buyer, txn.seller, txn.amount) == ("fulluser", "seller01", 10.0)

    def test_df_14_sell_line(self):
        """DF-14: a 03 line fills game_name, seller and amount."""
        txn = self.parser.parse_transaction(sell_line("Portal", "admin01", 25))
        assert (txn.game_name, txn.seller, txn.amount) == ("Portal", "admin01", 25.0)

    def test_df_15_buy_line(self):
        """DF-15: a 04 line fills game_name, seller, buyer and amount."""
        txn = self.parser.parse_transaction(buy_line("Celeste", "seller01", "newbie", 19.99))
        assert (txn.game_name, txn.seller, txn.buyer, txn.amount) == \
            ("Celeste", "seller01", "newbie", 19.99)

    def test_df_16_unknown_code_is_fatal(self):
        """DF-16: a code outside 00-06 raises BackEndInputError naming the file."""
        with pytest.raises(BackEndInputError) as info:
            self.parser.parse_transaction("09 junk")
        assert info.value.file_path == "merged.txt"
        assert "unknown transaction code" in info.value.description

    def test_df_17_keeps_original_line(self):
        """DF-17: the original line is kept for error messages."""
        line = user_line("06", "newbie", "BS", 100)
        assert self.parser.parse_transaction(line).line == line
