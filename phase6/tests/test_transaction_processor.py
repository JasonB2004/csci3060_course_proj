"""Statement coverage for transaction_processor.py (every TransactionProcessor method).

Expected behaviour comes from the spec's Back End constraints and the
Phase 4 design doc (section 5): a transaction that breaks a constraint is
skipped and logged as ``ERROR: <description> <transaction line>``, and
processing carries on.
"""

import pytest

from records import CollectionEntry, Game, User
from transaction_processor import TransactionProcessor
from conftest import make_session, make_txn


@pytest.fixture
def processor(users, games, collection):
    return TransactionProcessor(users, games, collection)


def error_lines(capsys):
    """Return the ERROR lines printed so far."""
    return [line for line in capsys.readouterr().out.splitlines() if line.startswith("ERROR:")]


class TestProcessorInit:
    """Method: TransactionProcessor.__init__ (statement coverage)."""

    def test_tp_01_stores_data_and_dispatch_table(self, users, games, collection):
        """TP-01: data is stored, actor_type starts empty, every code 00-06 has a handler."""
        processor = TransactionProcessor(users, games, collection)
        assert processor.users is users and processor.games is games
        assert processor.collection is collection
        assert processor.actor_type == ""
        assert sorted(processor.apply_by_code) == ["00", "01", "02", "03", "04", "05", "06"]


class TestProcessSessions:
    """Method: TransactionProcessor.process_sessions (statement coverage: loop body runs)."""

    def test_tp_02_processes_every_session_in_order(self, processor):
        """TP-02: two sessions are applied in order (create, then add credit to the new user)."""
        create = make_txn("01", username="newbie", user_type="BS", amount=0.0)
        credit = make_txn("06", username="newbie", amount=100.0)
        processor.process_sessions([make_session("AA", create), make_session("BS", credit)])
        assert processor.users["newbie"].credit == 100.0
        assert processor.actor_type == "BS"


class TestProcessSession:
    """Method: TransactionProcessor.process_session (statement coverage)."""

    def test_tp_03_sets_actor_and_applies_each_transaction(self, processor):
        """TP-03: actor_type comes from the session and its transactions are applied."""
        sell = make_txn("03", game_name="Portal", seller="admin01", amount=25.0)
        processor.process_session(make_session("AA", sell))
        assert processor.actor_type == "AA"
        assert processor.games[-1].name == "Portal"


class TestApply:
    """Method: TransactionProcessor.apply (statement coverage)."""

    def test_tp_04_dispatches_by_code(self, processor):
        """TP-04: a 06 transaction is routed to apply_add_credit."""
        processor.apply(make_txn("06", username="buyer01", amount=75.0))
        assert processor.users["buyer01"].credit == 75.0


class TestApplyEndOfSession:
    """Method: TransactionProcessor.apply_end_of_session (statement coverage)."""

    def test_tp_05_changes_nothing(self, processor, capsys):
        """TP-05: a 00 line changes no data and prints nothing."""
        before = {name: user.credit for name, user in processor.users.items()}
        processor.apply_end_of_session(make_txn("00", username="admin01", user_type="AA"))
        assert {name: user.credit for name, user in processor.users.items()} == before
        assert len(processor.games) == 2 and len(processor.collection) == 1
        assert capsys.readouterr().out == ""


class TestApplyCreate:
    """Method: TransactionProcessor.apply_create (statement coverage: all three branches)."""

    def test_tp_06_duplicate_username_rejected(self, processor, capsys):
        """TP-06: creating an existing username is logged and skipped."""
        processor.apply_create(make_txn("01", username="admin01", user_type="FS", amount=0.0))
        assert processor.users["admin01"].user_type == "AA"
        assert "username already exists" in error_lines(capsys)[0]

    def test_tp_07_account_manager_cannot_create_admin(self, processor, capsys):
        """TP-07: an AM actor creating an AA user is logged and skipped."""
        processor.actor_type = "AM"
        processor.apply_create(make_txn("01", username="boss", user_type="AA", amount=0.0))
        assert "boss" not in processor.users
        assert "account manager cannot create an admin" in error_lines(capsys)[0]

    def test_tp_08_new_user_added(self, processor):
        """TP-08: a new username is added with its type and starting credit."""
        processor.actor_type = "AM"
        processor.apply_create(make_txn("01", username="newbie", user_type="BS", amount=0.0))
        new_user = processor.users["newbie"]
        assert (new_user.user_type, new_user.credit) == ("BS", 0.0)


class TestApplyDelete:
    """Method: TransactionProcessor.apply_delete (statement coverage: all three branches)."""

    def test_tp_09_missing_user_rejected(self, processor, capsys):
        """TP-09: deleting a user who does not exist is logged and skipped."""
        processor.apply_delete(make_txn("02", username="ghost"))
        assert "user to delete does not exist" in error_lines(capsys)[0]

    def test_tp_10_account_manager_cannot_delete_admin(self, processor, capsys):
        """TP-10: an AM actor deleting an AA user is logged and skipped."""
        processor.actor_type = "AM"
        processor.apply_delete(make_txn("02", username="admin01"))
        assert "admin01" in processor.users
        assert "account manager cannot delete an admin" in error_lines(capsys)[0]

    def test_tp_11_user_and_their_games_removed(self, processor):
        """TP-11: the user and every game they were selling are removed."""
        processor.apply_delete(make_txn("02", username="fulluser"))
        assert "fulluser" not in processor.users
        assert [game.name for game in processor.games] == ["Celeste"]


class TestApplySell:
    """Method: TransactionProcessor.apply_sell (statement coverage)."""

    def test_tp_12_account_manager_cannot_sell(self, processor, capsys):
        """TP-12: an AM seller is logged and skipped."""
        processor.apply_sell(make_txn("03", game_name="Portal", seller="manager01", amount=25.0))
        assert len(processor.games) == 2
        assert "account manager cannot sell" in error_lines(capsys)[0]

    def test_tp_13_game_added(self, processor):
        """TP-13: the game is added to the available games."""
        processor.apply_sell(make_txn("03", game_name="Portal", seller="admin01", amount=25.0))
        last = processor.games[-1]
        assert (last.name, last.seller, last.price) == ("Portal", "admin01", 25.0)

    def test_tp_14_missing_seller_logged_not_crash(self, processor, capsys):
        """TP-14: a seller who no longer exists (deleted earlier today) is logged, not a crash."""
        processor.apply_sell(make_txn("03", game_name="Portal", seller="ghost", amount=25.0))
        assert len(processor.games) == 2
        assert "does not exist" in error_lines(capsys)[0]


class TestApplyBuy:
    """Method: TransactionProcessor.apply_buy (statement coverage)."""

    def test_tp_15_account_manager_cannot_buy(self, processor, capsys):
        """TP-15: an AM buyer is logged and skipped; no money moves."""
        processor.apply_buy(make_txn("04", game_name="Celeste", seller="seller01",
                                     buyer="manager01", amount=19.99))
        assert processor.users["manager01"].credit == 100.0
        assert "account manager cannot buy" in error_lines(capsys)[0]

    def test_tp_16_cannot_afford_rejected(self, processor, capsys):
        """TP-16: a buyer without enough credit is logged; no game is added."""
        processor.apply_buy(make_txn("04", game_name="Hades", seller="fulluser",
                                     buyer="seller01", amount=24.99))
        assert len(processor.collection) == 1
        assert "negative balance" in error_lines(capsys)[0]

    def test_tp_17_purchase_moves_money_and_adds_game(self, processor):
        """TP-17: the price moves buyer -> seller and the game joins the buyer's collection."""
        processor.apply_buy(make_txn("04", game_name="Celeste", seller="seller01",
                                     buyer="buyer01", amount=19.99))
        assert processor.users["buyer01"].credit == pytest.approx(10.01)
        assert processor.users["seller01"].credit == pytest.approx(39.99)
        last = processor.collection[-1]
        assert (last.game_name, last.owner) == ("Celeste", "buyer01")

    def test_tp_18_seller_deleted_earlier_logged_not_crash(self, processor, capsys):
        """TP-18: buying from a seller deleted in an earlier session is logged, not a crash."""
        delete = make_txn("02", username="seller01")
        buy = make_txn("04", game_name="Celeste", seller="seller01", buyer="buyer01", amount=19.99)
        processor.process_sessions([make_session("AA", delete), make_session("BS", buy)])
        assert processor.users["buyer01"].credit == 30.0
        assert "does not exist" in error_lines(capsys)[0]

    def test_tp_19_missing_buyer_logged_not_crash(self, processor, capsys):
        """TP-19: a buyer who no longer exists is logged, not a crash."""
        processor.apply_buy(make_txn("04", game_name="Celeste", seller="seller01",
                                     buyer="ghost", amount=19.99))
        assert processor.users["seller01"].credit == 20.0
        assert "does not exist" in error_lines(capsys)[0]


class TestApplyRefund:
    """Method: TransactionProcessor.apply_refund (statement coverage)."""

    def test_tp_20_refund_moves_money_seller_to_buyer(self, processor):
        """TP-20: the refund amount moves from seller to buyer."""
        processor.apply_refund(make_txn("05", buyer="fulluser", seller="seller01", amount=10.0))
        assert processor.users["fulluser"].credit == 60.0
        assert processor.users["seller01"].credit == 10.0

    def test_tp_21_seller_cannot_afford_rejected(self, processor, capsys):
        """TP-21: a refund that would make the seller negative is logged; no money moves."""
        processor.apply_refund(make_txn("05", buyer="fulluser", seller="seller01", amount=500.0))
        assert processor.users["seller01"].credit == 20.0
        assert "negative balance" in error_lines(capsys)[0]

    def test_tp_22_missing_user_logged_not_crash(self, processor, capsys):
        """TP-22: a refund naming a user who no longer exists is logged, not a crash."""
        processor.apply_refund(make_txn("05", buyer="ghost", seller="seller01", amount=5.0))
        assert processor.users["seller01"].credit == 20.0
        assert "does not exist" in error_lines(capsys)[0]


class TestApplyAddCredit:
    """Method: TransactionProcessor.apply_add_credit (statement coverage)."""

    def test_tp_23_sets_new_total(self, processor):
        """TP-23: the 06 amount is the user's new total (Front End C), so it replaces the balance."""
        processor.apply_add_credit(make_txn("06", username="buyer01", amount=130.0))
        assert processor.users["buyer01"].credit == 130.0

    def test_tp_24_missing_user_logged_not_crash(self, processor, capsys):
        """TP-24: adding credit to a user who no longer exists is logged, not a crash."""
        processor.apply_add_credit(make_txn("06", username="ghost", amount=130.0))
        assert "ghost" not in processor.users
        assert "does not exist" in error_lines(capsys)[0]


class TestTransferCredit:
    """Method: TransactionProcessor.transfer_credit (statement coverage: both branches)."""

    def test_tp_25_transfer_succeeds(self, processor):
        """TP-25: money moves and True is returned."""
        payer, payee = User("a", "FS", 50.0), User("b", "FS", 0.0)
        assert processor.transfer_credit(payer, payee, 20.0, make_txn("04")) is True
        assert (payer.credit, payee.credit) == (30.0, 20.0)

    def test_tp_26_insufficient_credit_rejected(self, processor, capsys):
        """TP-26: payer short of funds -> nothing moves, False returned, error names the payer."""
        payer, payee = User("a", "FS", 10.0), User("b", "FS", 0.0)
        assert processor.transfer_credit(payer, payee, 20.0, make_txn("04")) is False
        assert (payer.credit, payee.credit) == (10.0, 0.0)
        assert "a would have a negative balance" in error_lines(capsys)[0]

    def test_tp_27_exact_balance_allowed(self, processor):
        """TP-27: spending the whole balance leaves exactly zero (boundary)."""
        payer, payee = User("a", "FS", 20.0), User("b", "FS", 0.0)
        assert processor.transfer_credit(payer, payee, 20.0, make_txn("04")) is True
        assert payer.credit == 0.0

    def test_tp_28_cents_add_up_exactly(self, processor, capsys):
        """TP-28: $0.30 pays $0.10 then $0.20; the second payment must not be rejected."""
        payer, payee = User("a", "FS", 0.30), User("b", "FS", 0.0)
        assert processor.transfer_credit(payer, payee, 0.10, make_txn("04")) is True
        assert processor.transfer_credit(payer, payee, 0.20, make_txn("04")) is True
        assert payer.credit == 0.0
        assert error_lines(capsys) == []

    def test_tp_29_payee_over_maximum_credit_rejected(self, processor, capsys):
        """TP-29: a payment that would push the payee past $999,999.99 is logged and skipped
        (it would not fit the 9-character credit field)."""
        payer, payee = User("a", "FS", 100.0), User("b", "SS", 999950.0)
        assert processor.transfer_credit(payer, payee, 60.0, make_txn("04")) is False
        assert (payer.credit, payee.credit) == (100.0, 999950.0)
        assert "maximum credit" in error_lines(capsys)[0]


class TestReportFailure:
    """Method: TransactionProcessor.report_failure (statement coverage)."""

    def test_tp_30_prints_error_with_transaction_line(self, processor, capsys):
        """TP-30: the message is 'ERROR: <description> <transaction line>'."""
        processor.report_failure("Constraint: example", make_txn("04", line="04 the line"))
        assert capsys.readouterr().out == "ERROR: Constraint: example 04 the line\n"


class TestFindUser:
    """Method: TransactionProcessor.find_user (statement coverage: found and missing).

    Added in the Run 1 fix for the missing-user crashes (TP-14, TP-18, TP-19, TP-22, TP-24).
    """

    def test_tp_31_existing_user_returned(self, processor, capsys):
        """TP-31: an existing user is returned and nothing is printed."""
        assert processor.find_user("admin01", make_txn("06")) is processor.users["admin01"]
        assert capsys.readouterr().out == ""

    def test_tp_32_missing_user_logged(self, processor, capsys):
        """TP-32: a missing user returns None and logs 'user <name> does not exist'."""
        assert processor.find_user("ghost", make_txn("06", line="06 ghost")) is None
        assert error_lines(capsys) == ["ERROR: Constraint: user ghost does not exist 06 ghost"]
