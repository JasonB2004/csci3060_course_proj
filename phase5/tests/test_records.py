"""Statement-coverage unit tests for records.py (one constructor per class, no branches)."""

from records import CollectionEntry, Game, Session, Transaction, User


class TestUserInit:
    def test_u1_stores_fields(self):
        """U-1: username, type and credit are stored."""
        user = User("admin01", "AA", 500.0)
        assert (user.username, user.user_type, user.credit) == ("admin01", "AA", 500.0)


class TestGameInit:
    def test_g1_stores_fields(self):
        """G-1: name, seller and price are stored."""
        game = Game("Hades", "seller01", 24.99)
        assert (game.name, game.seller, game.price) == ("Hades", "seller01", 24.99)


class TestCollectionEntryInit:
    def test_ce1_stores_fields(self):
        """CE-1: game name and owner are stored."""
        entry = CollectionEntry("Hades", "buyer01")
        assert (entry.game_name, entry.owner) == ("Hades", "buyer01")


class TestTransactionInit:
    def test_t1_code_and_line_kept_other_fields_empty(self):
        """T-1: code and line are stored; every other field starts empty."""
        transaction = Transaction("04", "04 some line")
        assert transaction.code == "04"
        assert transaction.line == "04 some line"
        assert (transaction.username, transaction.user_type, transaction.buyer,
                transaction.seller, transaction.game_name) == ("", "", "", "", "")
        assert transaction.amount == 0.0


class TestSessionInit:
    def test_s1_actor_type_comes_from_closing_00_line(self):
        """S-1: the session keeps its transactions and takes actor_type from the last one."""
        first = Transaction("03", "03 ...")
        closing = Transaction("00", "00 ...")
        closing.user_type = "AM"
        session = Session([first, closing])
        assert session.transactions == [first, closing]
        assert session.actor_type == "AM"
