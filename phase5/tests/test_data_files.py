"""Statement-coverage unit tests for data_files.py.

TransactionFile.read is the method chosen for PATH coverage; its tests are in
test_path_coverage_transaction_file_read.py (they also give its statement coverage).
"""

import pytest

from conftest import buy_line, refund_line, sell_line, user_line, write_file
from data_files import AvailableGamesFile, GameCollectionFile, TransactionFile, UserAccountsFile
from file_format import BackEndInputError
from records import CollectionEntry, Game, User


class TestUserAccountsFile:
    """UserAccountsFile.__init__, read (loop), write (list comprehension)."""

    def test_ua1_init_stores_path(self):
        """UA-1: the path is stored."""
        assert UserAccountsFile("x.txt").file_path == "x.txt"

    def test_ua2_read_returns_users_keyed_by_name(self, tmp_path):
        """UA-2: each record becomes a User in a dict keyed by username."""
        path = write_file(tmp_path / "a.txt", ["admin01         AA 000500.00",
                                               "buyer01         FS 000050.25",
                                               "END" + " " * 25])
        users = UserAccountsFile(path).read()
        assert list(users) == ["admin01", "buyer01"]
        assert (users["buyer01"].user_type, users["buyer01"].credit) == ("FS", 50.25)

    def test_ua3_read_bad_credit_raises(self, tmp_path):
        """UA-3: a non-numeric credit field is a fatal error."""
        path = write_file(tmp_path / "a.txt", ["admin01         AA 00050O.00", "END"])
        with pytest.raises(BackEndInputError):
            UserAccountsFile(path).read()

    def test_ua4_write_uses_28_character_lines(self, tmp_path):
        """UA-4: every account is written as USERNAME(15) TYPE(2) CREDIT(9), then END."""
        path = str(tmp_path / "out.txt")
        UserAccountsFile(path).write({"admin01": User("admin01", "AA", 500.0)})
        assert open(path).read().splitlines() == ["admin01         AA 000500.00", "END" + " " * 25]


class TestAvailableGamesFile:
    """AvailableGamesFile.__init__, read, write."""

    def test_ag1_init_stores_path(self):
        """AG-1: the path is stored."""
        assert AvailableGamesFile("g.txt").file_path == "g.txt"

    def test_ag2_read_returns_games_in_order(self, tmp_path):
        """AG-2: each record becomes a Game, in file order."""
        path = write_file(tmp_path / "g.txt", ["Celeste                    seller01        019.99",
                                               "Hades                      fulluser        024.99",
                                               "END" + " " * 46])
        games = AvailableGamesFile(path).read()
        assert [(g.name, g.seller, g.price) for g in games] == [
            ("Celeste", "seller01", 19.99), ("Hades", "fulluser", 24.99)]

    def test_ag3_write_uses_49_character_lines(self, tmp_path):
        """AG-3: every game is written as GAME(26) SELLER(15) PRICE(6), then END."""
        path = str(tmp_path / "out.txt")
        AvailableGamesFile(path).write([Game("Hades", "seller01", 25.0)])
        assert open(path).read().splitlines() == [
            "Hades                      seller01        025.00", "END" + " " * 46]

    def test_ag4_read_game_named_end_something(self, tmp_path):
        """AG-4 (F9): a game called "END Zone" is read as a game, not taken as the END line."""
        path = write_file(tmp_path / "g.txt", ["END Zone                   seller01        010.00",
                                               "Hades                      fulluser        024.99",
                                               "END" + " " * 46])
        assert [g.name for g in AvailableGamesFile(path).read()] == ["END Zone", "Hades"]


class TestGameCollectionFile:
    """GameCollectionFile.__init__, read, write."""

    def test_gc1_init_stores_path(self):
        """GC-1: the path is stored."""
        assert GameCollectionFile("c.txt").file_path == "c.txt"

    def test_gc2_read_returns_entries(self, tmp_path):
        """GC-2: each record becomes a CollectionEntry."""
        path = write_file(tmp_path / "c.txt", ["Hades                      admin01        ",
                                               "END" + " " * 39])
        entries = GameCollectionFile(path).read()
        assert [(e.game_name, e.owner) for e in entries] == [("Hades", "admin01")]

    def test_gc3_write_uses_42_character_lines(self, tmp_path):
        """GC-3: every entry is written as GAME(26) OWNER(15), then END."""
        path = str(tmp_path / "out.txt")
        GameCollectionFile(path).write([CollectionEntry("Hades", "admin01")])
        assert open(path).read().splitlines() == [
            "Hades                      admin01        ", "END" + " " * 39]


class TestTransactionFileInit:
    def test_tf1_init_stores_path(self):
        """TF-1: the path is stored."""
        assert TransactionFile("t.txt").file_path == "t.txt"


class TestParseTransaction:
    """TransactionFile.parse_transaction: one test per branch of the if/elif chain."""

    def setup_method(self):
        self.reader = TransactionFile("merged.txt")

    def test_px1_user_line_code(self):
        """PX-1: a 01 line fills username, user_type and amount (first branch)."""
        transaction = self.reader.parse_transaction(user_line("01", "newbie", "BS", 10.5))
        assert (transaction.code, transaction.username, transaction.user_type,
                transaction.amount) == ("01", "newbie", "BS", 10.5)

    def test_px2_refund_line(self):
        """PX-2: a 05 line fills buyer, seller and amount."""
        transaction = self.reader.parse_transaction(refund_line("buyer01", "seller01", 10.0))
        assert (transaction.buyer, transaction.seller, transaction.amount) == (
            "buyer01", "seller01", 10.0)

    def test_px3_sell_line(self):
        """PX-3: a 03 line fills game_name, seller and amount."""
        transaction = self.reader.parse_transaction(sell_line("Portal", "admin01", 25.0))
        assert (transaction.game_name, transaction.seller, transaction.amount) == (
            "Portal", "admin01", 25.0)

    def test_px4_buy_line(self):
        """PX-4: a 04 line fills game_name, seller, buyer and amount."""
        transaction = self.reader.parse_transaction(
            buy_line("Celeste", "seller01", "newbie", 19.99))
        assert (transaction.game_name, transaction.seller, transaction.buyer,
                transaction.amount) == ("Celeste", "seller01", "newbie", 19.99)

    def test_px5_unknown_code_raises(self):
        """PX-5: a code outside 00-06 is a fatal error (else branch)."""
        with pytest.raises(BackEndInputError) as raised:
            self.reader.parse_transaction("09 something")
        assert "unknown transaction code '09'" in raised.value.description
        assert raised.value.file_path == "merged.txt"

    def test_px6_bad_amount_raises(self):
        """PX-6: a known code with a non-numeric amount is a fatal error."""
        with pytest.raises(BackEndInputError):
            self.reader.parse_transaction("06 newbie          BS 0001OO.00")
