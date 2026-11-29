"""Statement-coverage unit tests for transaction_processor.py (TransactionProcessor).

Every test uses the ``processor`` fixture from conftest.py:
    users:      admin01 AA 500.00, manager01 AM 100.00, buyer01 FS 50.00, seller01 SS 20.00
    games:      Hades (seller01, 25.00)
    collection: Celeste owned by buyer01
    actor_type: AA
"""

import pytest

from conftest import (add_credit, buy, create, delete, end_of_session, refund, sell)
from records import Session, User
from transaction_processor import TransactionProcessor

MAX_CREDIT = 999999.99


def game_names(processor):
    return [game.name for game in processor.games]


def owned(processor, owner):
    return [entry.game_name for entry in processor.collection if entry.owner == owner]


class TestInit:
    def test_tp1_stores_data_and_builds_code_table(self):
        """TP-1: users, games and collection are kept; every code 00-06 has a handler."""
        users, games, collection = {}, [], []
        tp = TransactionProcessor(users, games, collection)
        assert tp.users is users and tp.games is games and tp.collection is collection
        assert tp.actor_type == ""
        assert sorted(tp.apply_by_code) == ["00", "01", "02", "03", "04", "05", "06"]


class TestProcessSessions:
    def test_ps1_sessions_processed_in_order(self, processor):
        """PS-1: the second session sees the user created by the first (loop over sessions)."""
        first = Session([create("newbie", "FS", 10.0), end_of_session("admin01", "AA")])
        second = Session([add_credit("newbie", 60.0), end_of_session("admin01", "AA")])
        processor.process_sessions([first, second])
        assert processor.users["newbie"].credit == 60.0

    def test_ps2_no_sessions(self, processor):
        """PS-2: an empty list changes nothing (loop runs 0 times)."""
        processor.process_sessions([])
        assert len(processor.users) == 4


class TestProcessSession:
    def test_pss1_sets_actor_then_applies_each(self, processor, capsys):
        """PSS-1: actor_type comes from the session, so an AM session can't create an admin."""
        session = Session([create("boss", "AA"), end_of_session("manager01", "AM")])
        processor.process_session(session)
        assert processor.actor_type == "AM"
        assert "boss" not in processor.users
        assert "account manager cannot create an admin" in capsys.readouterr().out


class TestApply:
    def test_ap1_dispatches_by_code(self, processor):
        """AP-1: a 01 transaction reaches apply_create."""
        processor.apply(create("newbie", "BS", 5.0))
        assert processor.users["newbie"].credit == 5.0


class TestApplyEndOfSession:
    def test_eos1_changes_nothing(self, processor, capsys):
        """EOS-1: a 00 line leaves all data alone and prints nothing."""
        processor.apply_end_of_session(end_of_session("admin01", "AA", 500.0))
        assert len(processor.users) == 4 and game_names(processor) == ["Hades"]
        assert capsys.readouterr().out == ""


class TestApplyCreate:
    def test_cr1_adds_new_user(self, processor):
        """CR-1: a new name is added with its type and credit (else branch)."""
        processor.apply_create(create("newbie", "BS", 10.0))
        user = processor.users["newbie"]
        assert (user.user_type, user.credit) == ("BS", 10.0)

    def test_cr2_duplicate_name_rejected(self, processor, capsys):
        """CR-2: an existing name is rejected and the old account kept (if branch)."""
        processor.apply_create(create("buyer01", "AA", 999.0))
        assert processor.users["buyer01"].credit == 50.0
        assert "ERROR: Constraint: username already exists 01 buyer01" in capsys.readouterr().out

    def test_cr3_account_manager_cannot_create_admin(self, processor, capsys):
        """CR-3: an AM actor creating an AA user is rejected (elif branch)."""
        processor.actor_type = "AM"
        processor.apply_create(create("boss", "AA"))
        assert "boss" not in processor.users
        assert "account manager cannot create an admin" in capsys.readouterr().out

    def test_cr4_account_manager_can_create_standard_user(self, processor):
        """CR-4: an AM actor may create a non-admin user."""
        processor.actor_type = "AM"
        processor.apply_create(create("newbie", "FS"))
        assert "newbie" in processor.users


class TestApplyDelete:
    def test_dl1_removes_user_and_their_games(self, processor):
        """DL-1: the user and every game they were selling are removed (else branch)."""
        processor.apply_delete(delete("seller01", "SS"))
        assert "seller01" not in processor.users
        assert game_names(processor) == []

    def test_dl2_missing_user_rejected(self, processor, capsys):
        """DL-2: deleting a user who doesn't exist is reported (if branch)."""
        processor.apply_delete(delete("ghost"))
        assert len(processor.users) == 4
        assert "user to delete does not exist" in capsys.readouterr().out

    def test_dl3_account_manager_cannot_delete_admin(self, processor, capsys):
        """DL-3: an AM actor deleting an AA user is rejected (elif branch)."""
        processor.actor_type = "AM"
        processor.apply_delete(delete("admin01", "AA"))
        assert "admin01" in processor.users
        assert "account manager cannot delete an admin" in capsys.readouterr().out

    def test_dl4_account_manager_can_delete_standard_user(self, processor):
        """DL-4: an AM actor may delete a non-admin user."""
        processor.actor_type = "AM"
        processor.apply_delete(delete("buyer01"))
        assert "buyer01" not in processor.users


class TestApplySell:
    def test_sl1_adds_game(self, processor):
        """SL-1: the game is added for sale (else branch)."""
        processor.apply_sell(sell("Portal", "admin01", 25.0))
        assert game_names(processor) == ["Hades", "Portal"]
        assert processor.games[-1].seller == "admin01"

    def test_sl2_account_manager_cannot_sell(self, processor, capsys):
        """SL-2: an AM seller is rejected."""
        processor.apply_sell(sell("Portal", "manager01", 25.0))
        assert game_names(processor) == ["Hades"]
        assert "account manager cannot sell" in capsys.readouterr().out

    def test_sl3_duplicate_game_name_rejected(self, processor, capsys):
        """SL-3 (F4): a game name already for sale is rejected; spec says names are unique."""
        processor.apply_sell(sell("Hades", "admin01", 5.0))
        assert game_names(processor) == ["Hades"]
        assert "game name already for sale" in capsys.readouterr().out

    def test_sl4_unknown_seller_reported_not_crash(self, processor, capsys):
        """SL-4 (F1): a seller who doesn't exist is an ERROR line, not a KeyError crash."""
        processor.apply_sell(sell("Portal", "ghost", 25.0))
        assert game_names(processor) == ["Hades"]
        assert "ERROR: Constraint: user ghost does not exist" in capsys.readouterr().out


class TestApplyBuy:
    def test_by1_moves_money_and_adds_to_collection(self, processor, capsys):
        """BY-1: price moves buyer -> seller and the buyer now owns the game."""
        processor.apply_buy(buy("Hades", "seller01", "buyer01", 25.0))
        assert processor.users["buyer01"].credit == 25.0
        assert processor.users["seller01"].credit == 45.0
        assert owned(processor, "buyer01") == ["Celeste", "Hades"]
        assert capsys.readouterr().out == ""

    def test_by2_account_manager_cannot_buy(self, processor, capsys):
        """BY-2: an AM buyer is rejected and no money moves."""
        processor.apply_buy(buy("Hades", "seller01", "manager01", 25.0))
        assert processor.users["manager01"].credit == 100.0
        assert owned(processor, "manager01") == []
        assert "account manager cannot buy" in capsys.readouterr().out

    def test_by3_buyer_cannot_afford(self, processor, capsys):
        """BY-3: a buyer who can't afford the game is rejected (transfer returns False)."""
        processor.users["buyer01"].credit = 10.0
        processor.apply_buy(buy("Hades", "seller01", "buyer01", 25.0))
        assert processor.users["buyer01"].credit == 10.0
        assert owned(processor, "buyer01") == ["Celeste"]
        assert "buyer01 would have a negative balance" in capsys.readouterr().out

    def test_by4_seller_deleted_earlier(self, processor, capsys):
        """BY-4 (F1): buying from a seller deleted earlier that day is reported, not a crash."""
        processor.apply_delete(delete("seller01", "SS"))
        processor.apply_buy(buy("Hades", "seller01", "buyer01", 25.0))
        assert processor.users["buyer01"].credit == 50.0
        assert "user seller01 does not exist" in capsys.readouterr().out

    def test_by5_buyer_does_not_exist(self, processor, capsys):
        """BY-5 (F1): a buyer who doesn't exist is reported, not a crash."""
        processor.apply_buy(buy("Hades", "seller01", "ghost", 25.0))
        assert processor.users["seller01"].credit == 20.0
        assert "user ghost does not exist" in capsys.readouterr().out

    def test_by6_game_not_for_sale(self, processor, capsys):
        """BY-6 (F6): buying a game nobody is selling is rejected."""
        processor.apply_buy(buy("Portal", "seller01", "buyer01", 10.0))
        assert processor.users["buyer01"].credit == 50.0
        assert owned(processor, "buyer01") == ["Celeste"]
        assert "not for sale by that seller" in capsys.readouterr().out

    def test_by7_game_sold_by_someone_else(self, processor, capsys):
        """BY-7 (F6): buying Hades 'from' admin01, who isn't its seller, is rejected."""
        processor.apply_buy(buy("Hades", "admin01", "buyer01", 25.0))
        assert processor.users["admin01"].credit == 500.0
        assert "not for sale by that seller" in capsys.readouterr().out

    def test_by8_buyer_already_owns_game(self, processor, capsys):
        """BY-8 (F6): buying a game already in the buyer's collection is rejected."""
        processor.games.append(processor.games[0].__class__("Celeste", "seller01", 19.99))
        processor.apply_buy(buy("Celeste", "seller01", "buyer01", 19.99))
        assert processor.users["buyer01"].credit == 50.0
        assert owned(processor, "buyer01") == ["Celeste"]
        assert "already owns" in capsys.readouterr().out

    def test_by9_seller_would_pass_max_credit(self, processor, capsys):
        """BY-9 (F8): a sale that would take the seller over 999,999.99 is rejected."""
        processor.users["seller01"].credit = MAX_CREDIT - 10.0
        processor.apply_buy(buy("Hades", "seller01", "buyer01", 25.0))
        assert processor.users["buyer01"].credit == 50.0
        assert processor.users["seller01"].credit == MAX_CREDIT - 10.0
        assert "maximum credit" in capsys.readouterr().out


class TestApplyRefund:
    def test_rf1_moves_money_seller_to_buyer(self, processor):
        """RF-1: the amount moves from seller to buyer."""
        processor.apply_refund(refund("buyer01", "seller01", 15.0))
        assert processor.users["seller01"].credit == 5.0
        assert processor.users["buyer01"].credit == 65.0

    def test_rf2_seller_cannot_afford(self, processor, capsys):
        """RF-2: a refund larger than the seller's balance is rejected."""
        processor.apply_refund(refund("buyer01", "seller01", 500.0))
        assert processor.users["seller01"].credit == 20.0
        assert "seller01 would have a negative balance" in capsys.readouterr().out

    def test_rf3_buyer_does_not_exist(self, processor, capsys):
        """RF-3 (F1): a refund to a user who doesn't exist is reported, not a crash."""
        processor.apply_refund(refund("ghost", "seller01", 5.0))
        assert processor.users["seller01"].credit == 20.0
        assert "user ghost does not exist" in capsys.readouterr().out

    def test_rf4_seller_does_not_exist(self, processor, capsys):
        """RF-4 (F1): a refund from a user who doesn't exist is reported, not a crash."""
        processor.apply_refund(refund("buyer01", "ghost", 5.0))
        assert processor.users["buyer01"].credit == 50.0
        assert "user ghost does not exist" in capsys.readouterr().out


class TestApplyAddCredit:
    def test_ac1_sets_new_total(self, processor):
        """AC-1: the 06 amount is the user's new total (Front End C writes the total)."""
        processor.apply_add_credit(add_credit("buyer01", 150.0))
        assert processor.users["buyer01"].credit == 150.0

    def test_ac2_user_does_not_exist(self, processor, capsys):
        """AC-2 (F1): add credit for a user who doesn't exist is reported, not a crash."""
        processor.apply_add_credit(add_credit("ghost", 10.0))
        assert "ghost" not in processor.users
        assert "user ghost does not exist" in capsys.readouterr().out

    @pytest.mark.xfail(reason="F3, known limitation: the 06 line holds Front End C's new total, "
                              "not the amount added, so the Back End can't re-apply only the "
                              "added amount after it rejected an earlier transaction")
    def test_ac3_rejected_buy_then_add_credit(self, processor):
        """AC-3 (F3): buyer01 (50.00) buys Hades for 25.00, but the Back End rejects it
        (seller at max credit). The Front End thought the balance was 25.00 and wrote
        06 with 125.00 after adding 100.00. The right balance is 150.00."""
        processor.users["seller01"].credit = MAX_CREDIT
        processor.apply_buy(buy("Hades", "seller01", "buyer01", 25.0))
        processor.apply_add_credit(add_credit("buyer01", 125.0))
        assert processor.users["buyer01"].credit == 150.0


class TestFindUser:
    """find_user (added in Phase 5 as part of the F1 fix)."""

    def test_fu1_existing_user(self, processor, capsys):
        """FU-1: an existing user is returned and nothing is printed."""
        assert processor.find_user("admin01", create("x", "FS")).username == "admin01"
        assert capsys.readouterr().out == ""

    def test_fu2_missing_user(self, processor, capsys):
        """FU-2: a missing user returns None and prints a constraint error with the line."""
        transaction = sell("Portal", "ghost", 1.0)
        assert processor.find_user("ghost", transaction) is None
        assert capsys.readouterr().out == (
            f"ERROR: Constraint: user ghost does not exist {transaction.line}\n")


class TestFindGame:
    """find_game (added in Phase 5 for the F4/F6 fixes)."""

    def test_fg1_game_for_sale(self, processor):
        """FG-1: a game for sale is found (return inside loop)."""
        assert processor.find_game("Hades").seller == "seller01"

    def test_fg2_game_not_for_sale(self, processor):
        """FG-2: an unknown game gives None (loop ends, return None)."""
        assert processor.find_game("Portal") is None


class TestOwnsGame:
    """owns_game (added in Phase 5 for the F6 fix)."""

    def test_og1_owner_has_game(self, processor):
        """OG-1: buyer01 owns Celeste."""
        assert processor.owns_game("buyer01", "Celeste") is True

    def test_og2_other_user_does_not(self, processor):
        """OG-2: admin01 doesn't own Celeste."""
        assert processor.owns_game("admin01", "Celeste") is False


class TestTransferCredit:
    def test_tc1_moves_money(self, processor):
        """TC-1: payer goes down, payee goes up, returns True."""
        payer, payee = processor.users["buyer01"], processor.users["seller01"]
        assert processor.transfer_credit(payer, payee, 30.0, buy("x", "y", "z", 30.0)) is True
        assert (payer.credit, payee.credit) == (20.0, 50.0)

    def test_tc2_negative_balance_rejected(self, processor, capsys):
        """TC-2: payer can't go below zero; returns False and nothing moves."""
        payer, payee = processor.users["seller01"], processor.users["buyer01"]
        assert processor.transfer_credit(payer, payee, 20.01, refund("b", "s", 20.01)) is False
        assert (payer.credit, payee.credit) == (20.0, 50.0)
        assert "seller01 would have a negative balance" in capsys.readouterr().out

    def test_tc3_exact_balance_allowed(self, processor):
        """TC-3: paying exactly the whole balance leaves 0.00 and is allowed (boundary)."""
        payer, payee = processor.users["seller01"], processor.users["buyer01"]
        assert processor.transfer_credit(payer, payee, 20.0, refund("b", "s", 20.0)) is True
        assert payer.credit == 0.0

    def test_tc4_cents_do_not_drift_and_block_a_valid_buy(self, processor):
        """TC-4 (F2): 0.30 paid as three 0.10 payments must all succeed and leave 0.00.
        With plain floats the balance becomes 0.0999... before the third, so it is rejected."""
        payer = User("cents", "FS", 0.30)
        payee = processor.users["seller01"]
        results = [processor.transfer_credit(payer, payee, 0.10, buy("x", "y", "z", 0.10))
                   for _ in range(3)]
        assert results == [True, True, True]
        assert payer.credit == 0.0

    def test_tc5_ten_small_payments_leave_exact_zero(self, processor):
        """TC-5 (F2): 1.00 paid out as ten 0.10 payments leaves exactly 0.00."""
        payer = User("cents", "FS", 1.00)
        for _ in range(10):
            processor.transfer_credit(payer, processor.users["seller01"], 0.10,
                                      buy("x", "y", "z", 0.10))
        assert payer.credit == 0.0

    def test_tc6_payee_over_max_credit_rejected(self, processor, capsys):
        """TC-6 (F8): payee would end above 999,999.99, which doesn't fit the 9-char field."""
        payee = User("rich", "FS", MAX_CREDIT)
        payer = processor.users["buyer01"]
        assert processor.transfer_credit(payer, payee, 0.01, refund("r", "b", 0.01)) is False
        assert (payer.credit, payee.credit) == (50.0, MAX_CREDIT)
        assert "rich would go over the maximum credit" in capsys.readouterr().out

    def test_tc7_payee_exactly_at_max_allowed(self, processor):
        """TC-7: reaching exactly 999,999.99 is allowed (boundary)."""
        payee = User("rich", "FS", MAX_CREDIT - 10.0)
        assert processor.transfer_credit(processor.users["buyer01"], payee, 10.0,
                                         refund("r", "b", 10.0)) is True
        assert payee.credit == MAX_CREDIT


class TestReportFailure:
    def test_rp1_prints_error_description_and_line(self, processor, capsys):
        """RP-1: output is exactly 'ERROR: <description> <transaction line>'."""
        transaction = create("newbie", "FS", 0.0)
        processor.report_failure("Constraint: example", transaction)
        assert capsys.readouterr().out == f"ERROR: Constraint: example {transaction.line}\n"
