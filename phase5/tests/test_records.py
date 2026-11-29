"""Statement coverage for records.py.

Every method here is straight-line code (no branches or loops), so one
test per method executes every statement.
"""

from records import CollectionEntry, Game, Session, Transaction, User
from conftest import make_txn


class TestUserInit:
    """Method: User.__init__ (statement coverage)."""

    def test_rec_01_stores_fields(self):
        """REC-01: all three fields are stored as given."""
        user = User("admin01", "AA", 500.0)
        assert (user.username, user.user_type, user.credit) == ("admin01", "AA", 500.0)


class TestGameInit:
    """Method: Game.__init__ (statement coverage)."""

    def test_rec_02_stores_fields(self):
        """REC-02: name, seller and price are stored as given."""
        game = Game("Celeste", "seller01", 19.99)
        assert (game.name, game.seller, game.price) == ("Celeste", "seller01", 19.99)


class TestCollectionEntryInit:
    """Method: CollectionEntry.__init__ (statement coverage)."""

    def test_rec_03_stores_fields(self):
        """REC-03: game name and owner are stored as given."""
        entry = CollectionEntry("Hades", "admin01")
        assert (entry.game_name, entry.owner) == ("Hades", "admin01")


class TestTransactionInit:
    """Method: Transaction.__init__ (statement coverage)."""

    def test_rec_04_code_line_and_empty_defaults(self):
        """REC-04: code and line are stored; every other field starts empty."""
        transaction = Transaction("04", "04 some line")
        assert transaction.code == "04"
        assert transaction.line == "04 some line"
        assert (transaction.username, transaction.user_type, transaction.buyer,
                transaction.seller, transaction.game_name) == ("", "", "", "", "")
        assert transaction.amount == 0.0


class TestSessionInit:
    """Method: Session.__init__ (statement coverage)."""

    def test_rec_05_actor_type_from_closing_00(self):
        """REC-05: actor_type is taken from the last (00) line of the session."""
        sell = make_txn("03", game_name="Portal", seller="admin01", amount=25.0)
        end = make_txn("00", username="manager01", user_type="AM")
        session = Session([sell, end])
        assert session.transactions == [sell, end]
        assert session.actor_type == "AM"
