"""Phase 6 regression tests for the integration defects found by the Weekly run.

D1: a 06 line from a later session overwrote credit changes made by earlier
    sessions the same day (Front End C writes the total the session saw).
D2: the same buyer could buy the same game in two sessions on one day.
D3: two sessions on one day could list games with the same name.
"""

import pytest

from conftest import make_session, make_txn
from records import CollectionEntry, Game
from transaction_processor import TransactionProcessor


@pytest.fixture
def processor(users, games, collection):
    return TransactionProcessor(users, games, collection)


def error_lines(capsys):
    return [line for line in capsys.readouterr().out.splitlines() if line.startswith("ERROR")]


class TestFrontEndCredit:
    """Method: TransactionProcessor.front_end_credit (statement coverage)."""

    def test_it_01_start_of_day_balance_by_default(self, processor):
        """IT-01: with nothing done this session, the view is last night's balance."""
        assert processor.front_end_credit("buyer01") == 30.0

    def test_it_02_unknown_or_new_user_is_zero(self, processor):
        """IT-02: a user created today starts at 0 in the Front End's view."""
        assert processor.front_end_credit("newbie") == 0.0

    def test_it_03_balance_is_not_today_but_start_of_day(self, processor):
        """IT-03: changing the real balance does not change the start-of-day view."""
        processor.users["buyer01"].credit = 5.0
        assert processor.front_end_credit("buyer01") == 30.0


class TestTrackFrontEndView:
    """Method: TransactionProcessor.track_front_end_view (statement coverage)."""

    def test_it_04_buy_moves_view_both_ways(self, processor):
        """IT-04: a 04 line lowers the buyer's view and raises the seller's."""
        processor.track_front_end_view(make_txn("04", buyer="buyer01", seller="seller01", amount=10.0))
        assert processor.front_end_view == {"buyer01": 20.0, "seller01": 30.0}

    def test_it_05_refund_moves_view_both_ways(self, processor):
        """IT-05: a 05 line raises the buyer's view and lowers the seller's."""
        processor.track_front_end_view(make_txn("05", buyer="buyer01", seller="seller01", amount=10.0))
        assert processor.front_end_view == {"buyer01": 40.0, "seller01": 10.0}

    def test_it_06_create_and_addcredit_set_view(self, processor):
        """IT-06: 01 and 06 lines carry the user's credit as the Front End sees it."""
        processor.track_front_end_view(make_txn("01", username="newbie", amount=0.0))
        processor.track_front_end_view(make_txn("06", username="buyer01", amount=80.0))
        assert processor.front_end_view == {"newbie": 0.0, "buyer01": 80.0}

    def test_it_07_other_codes_ignored(self, processor):
        """IT-07: 00, 02 and 03 lines don't touch the view."""
        for code in ("00", "02", "03"):
            processor.track_front_end_view(make_txn(code, username="buyer01", seller="buyer01", amount=1.0))
        assert processor.front_end_view == {}

    def test_it_08_rejected_buy_still_tracked(self, processor, capsys):
        """IT-08: the Front End recorded the buy, so its view changes even if the Back End rejects it."""
        processor.apply(make_txn("04", game_name="Celeste", seller="seller01", buyer="buyer01",
                                 amount=19.99))
        processor.users["buyer01"].credit = 0.0  # pretend an earlier session spent it
        processor.apply(make_txn("04", game_name="Hades", seller="fulluser", buyer="buyer01",
                                 amount=5.0))
        assert processor.front_end_credit("buyer01") == 5.01


class TestApplyAddCreditAcrossSessions:
    """Method: TransactionProcessor.apply_add_credit (Phase 6 regression, D1)."""

    def test_it_09_later_session_keeps_earlier_purchase(self, processor):
        """IT-09: session A buys, session B (same day) adds credit; the purchase is kept."""
        buy = make_txn("04", game_name="Celeste", seller="seller01", buyer="buyer01", amount=19.99)
        processor.process_session(make_session("BS", buy))
        # Session B's Front End started at 30.00, so it writes 30 + 50 = 80.
        credit = make_txn("06", username="buyer01", amount=80.0)
        processor.process_session(make_session("BS", credit))
        assert processor.users["buyer01"].credit == 60.01  # 30 - 19.99 + 50

    def test_it_10_two_sessions_both_add_credit(self, processor):
        """IT-10: admin adds 200 in session A and the user adds 100 in session B: both count."""
        processor.process_session(make_session("AA", make_txn("06", username="buyer01", amount=230.0)))
        processor.process_session(make_session("BS", make_txn("06", username="buyer01", amount=130.0)))
        assert processor.users["buyer01"].credit == 330.0

    def test_it_11_same_session_buy_then_addcredit(self, processor):
        """IT-11: inside one session the 06 total already includes the earlier buy."""
        buy = make_txn("04", game_name="Celeste", seller="seller01", buyer="fulluser", amount=19.99)
        credit = make_txn("06", username="fulluser", amount=130.01)  # 50 - 19.99 + 100
        processor.process_session(make_session("FS", buy, credit))
        assert processor.users["fulluser"].credit == 130.01

    def test_it_12_over_maximum_rejected(self, processor, capsys):
        """IT-12: credit that would pass 999,999.99 is logged and skipped."""
        processor.users["buyer01"].credit = 999990.0
        processor.apply_add_credit(make_txn("06", username="buyer01", amount=50.0, line="06 buyer01"))
        assert processor.users["buyer01"].credit == 999990.0
        assert error_lines(capsys) == [
            "ERROR: Constraint: buyer01 would exceed the maximum credit 06 buyer01"]


class TestApplyBuyAlreadyOwned:
    """Method: TransactionProcessor.apply_buy (Phase 6 regression, D2)."""

    def test_it_13_second_purchase_same_day_rejected(self, processor, capsys):
        """IT-13: a buyer who already owns the game is not charged again and gets no duplicate row."""
        processor.collection.append(CollectionEntry("Celeste", "buyer01"))
        processor.apply_buy(make_txn("04", game_name="Celeste", seller="seller01", buyer="buyer01",
                                     amount=19.99, line="04 Celeste"))
        assert processor.users["buyer01"].credit == 30.0
        assert processor.users["seller01"].credit == 20.0
        assert sum(e.owner == "buyer01" for e in processor.collection) == 1
        assert error_lines(capsys) == ["ERROR: Constraint: buyer already owns this game 04 Celeste"]


class TestApplySellDuplicateName:
    """Method: TransactionProcessor.apply_sell (Phase 6 regression, D3)."""

    def test_it_14_name_already_listed_rejected(self, processor, capsys):
        """IT-14: a second game with a listed name is logged and skipped."""
        processor.apply_sell(make_txn("03", game_name="Celeste", seller="fulluser", amount=5.0,
                                      line="03 Celeste"))
        assert [g.name for g in processor.games].count("Celeste") == 1
        assert error_lines(capsys) == ["ERROR: Constraint: game name already exists 03 Celeste"]

    def test_it_15_new_name_still_listed(self, processor):
        """IT-15: a new name is still added."""
        processor.apply_sell(make_txn("03", game_name="Terraria", seller="fulluser", amount=9.99))
        assert isinstance(processor.games[-1], Game)
        assert (processor.games[-1].name, processor.games[-1].seller) == ("Terraria", "fulluser")
