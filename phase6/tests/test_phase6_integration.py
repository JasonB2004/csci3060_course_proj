"""Phase 6 integration tests.

TestCreditAcrossSessions / TestUniqueGameNames: the Back End fixes for integration
defects D1 and D2 (see docs/phase6_report.md).
TestDailyScript / TestWeeklyScript: run the real scripts, Front End and Back End on the
sessions in sessions/ and check the files they write.
"""

import os
import pathlib
import shutil
import subprocess
import tempfile

import pytest

from conftest import buy_line, make_session, make_txn, sell_line, user_line
from records import Game, User
from transaction_processor import TransactionProcessor

PHASE6 = pathlib.Path(__file__).resolve().parent.parent


def processor_with(**balances):
    users = {name: User(name, utype, credit) for name, (utype, credit) in balances.items()}
    return TransactionProcessor(users, [Game("Hades", "alice", 25.0)], [])


def buy(game, seller, buyer, price):
    return make_txn("04", line=buy_line(game, seller, buyer, price), game_name=game,
                    seller=seller, buyer=buyer, amount=price)


def add_credit(username, user_type, new_total):
    return make_txn("06", line=user_line("06", username, user_type, new_total),
                    username=username, user_type=user_type, amount=new_total)


class TestCreditAcrossSessions:
    """D1: a 06 line holds the new total as its own session saw it."""

    def test_d1_buy_then_admin_adds_credit_in_later_session(self):
        tp = processor_with(alice=("FS", 200.0), bob=("BS", 100.0), admin01=("AA", 1000.0))
        tp.process_sessions([
            make_session("BS", buy("Hades", "alice", "bob", 25.0)),       # bob: 100 -> 75
            make_session("AA", add_credit("bob", "BS", 200.0)),           # admin saw 100, added 100
        ])
        assert tp.users["bob"].credit == 175.0
        assert tp.users["alice"].credit == 225.0

    def test_d1_two_sessions_add_credit_to_same_user(self):
        tp = processor_with(dave=("BS", 0.0))
        tp.process_sessions([make_session("AA", add_credit("dave", "BS", 50.0)),
                             make_session("BS", add_credit("dave", "BS", 30.0))])
        assert tp.users["dave"].credit == 80.0

    def test_d1_several_adds_in_one_session(self):
        tp = processor_with(carol=("FS", 10.0))
        tp.process_sessions([make_session("FS", add_credit("carol", "FS", 60.0),
                                          add_credit("carol", "FS", 160.0))])
        assert tp.users["carol"].credit == 160.0

    def test_d1_buy_then_add_credit_in_same_session(self):
        tp = processor_with(alice=("FS", 200.0), carol=("FS", 30.0))
        tp.process_sessions([make_session("FS", buy("Hades", "alice", "carol", 25.0),
                                          add_credit("carol", "FS", 105.0))])   # 30 - 25 + 100
        assert tp.users["carol"].credit == 105.0

    def test_d1_user_created_and_credited_in_same_session(self):
        tp = processor_with(admin01=("AA", 1000.0))
        tp.process_sessions([make_session(
            "AA", make_txn("01", line=user_line("01", "frank", "SS", 0), username="frank",
                           user_type="SS", amount=0.0),
            add_credit("frank", "SS", 40.0))])
        assert tp.users["frank"].credit == 40.0

    def test_d1_back_end_rejected_buy_does_not_cost_the_buyer(self):
        """Phase 5 known limitation F3: the Front End deducted a buy the Back End rejected."""
        tp = processor_with(alice=("FS", 999990.0), bob=("BS", 50.0))
        tp.process_sessions([make_session("BS", buy("Hades", "alice", "bob", 25.0),  # alice over max
                                          add_credit("bob", "BS", 125.0))])          # 50 - 25 + 100
        assert tp.users["bob"].credit == 150.0

    def test_d1_add_credit_over_maximum_rejected(self, capsys):
        tp = processor_with(rich=("FS", 999900.0))
        tp.process_sessions([make_session("AA", add_credit("rich", "FS", 999950.0)),
                             make_session("AA", add_credit("rich", "FS", 999950.0))])
        assert tp.users["rich"].credit == 999950.0
        assert "maximum credit" in capsys.readouterr().out


class TestUniqueGameNames:
    """D2: two sessions on one day can each sell a new game with the same name."""

    def test_d2_second_game_with_same_name_rejected(self, capsys):
        tp = processor_with(sam=("SS", 0.0), alice=("FS", 0.0))
        tp.process_sessions([
            make_session("SS", make_txn("03", line=sell_line("Hollow Knight", "sam", 14.99),
                                        game_name="Hollow Knight", seller="sam", amount=14.99)),
            make_session("FS", make_txn("03", line=sell_line("Hollow Knight", "alice", 9.99),
                                        game_name="Hollow Knight", seller="alice", amount=9.99)),
        ])
        assert [(g.name, g.seller) for g in tp.games] == [("Hades", "alice"), ("Hollow Knight", "sam")]
        assert "already for sale" in capsys.readouterr().out


def read(path):
    return pathlib.Path(path).read_text().splitlines()


@pytest.fixture(scope="module")
def week():
    """One full weekly run into a scratch copy of phase6, removed afterwards."""
    tmp = pathlib.Path(tempfile.mkdtemp())
    copy = tmp / "phase6"
    shutil.copytree(PHASE6, copy, ignore=shutil.ignore_patterns("runs", "__pycache__", "distribution-system"))
    result = subprocess.run(["bash", str(copy / "weekly.sh"), "test_week"], capture_output=True, text=True)
    yield copy / "runs" / "test_week", result
    shutil.rmtree(tmp)


class TestDailyScript:
    def test_one_transaction_file_per_session(self, week):
        run, result = week
        assert result.returncode == 0, result.stdout + result.stderr
        sessions = sorted((PHASE6 / "sessions" / "day1").glob("*.txt"))
        assert len(list((run / "day1" / "transactions").glob("session_*.atf"))) == len(sessions)

    def test_merged_file_is_sessions_then_empty_session(self, week):
        run, _ = week
        day = run / "day1"
        parts = []
        for f in sorted((day / "transactions").glob("session_*.atf")):
            parts += read(f)
        merged = read(day / "merged_transactions.atf")
        assert merged[:-1] == parts
        assert merged[-1] == "00                    000000.00"

    def test_data_files_have_fixed_width_lines_and_end(self, week):
        run, _ = week
        for day in range(1, 6):
            for name, width in (("accounts.txt", 28), ("games.txt", 49), ("collection.txt", 42)):
                lines = read(run / f"day{day}" / name)
                assert lines[-1].strip() == "END", (day, name)
                assert all(len(line) == width for line in lines), (day, name)

    def test_day1_balances(self, week):
        run, _ = week
        accounts = {line[:15].strip(): float(line[19:]) for line in read(run / "day1" / "accounts.txt")[:-1]}
        assert accounts["bob"] == 175.0         # 100 - 25 (Hades) + 100 (admin credit)
        assert accounts["alice"] == 210.0       # 200 - 15 (Stardew Valley) + 25 (Hades)
        assert accounts["sam"] == 115.0         # 50 + 15 (Stardew Valley) + 50 (manager credit)
        assert accounts["carol"] == 0.0 and accounts["eve"] == 0.0


class TestWeeklyScript:
    def test_each_day_starts_from_previous_day(self, week):
        """A user created on day 1 logs in on day 2; a game sold on day 2 is bought on day 3."""
        run, _ = week
        assert "Login successful, welcome carol" in (run / "day2" / "frontend_logs" / "session_02.log").read_text()
        assert any(l.startswith("Terraria") and "bob" in l for l in read(run / "day3" / "collection.txt"))

    def test_final_balances_after_week(self, week):
        run, _ = week
        accounts = {line[:15].strip(): float(line[19:]) for line in read(run / "day5" / "accounts.txt")[:-1]}
        assert accounts == {"admin01": 1000.0, "manager01": 500.0, "alice": 355.0, "bob": 164.01,
                            "carol": 215.99, "eve": 0.0, "frank": 0.0}

    def test_deleted_users_and_their_games_are_gone(self, week):
        run, _ = week
        names = [l[:15].strip() for l in read(run / "day5" / "accounts.txt")]
        assert "dave" not in names and "sam" not in names
        assert not any("sam" in l[27:42] for l in read(run / "day5" / "games.txt"))

    def test_no_duplicate_game_names_any_day(self, week):
        run, _ = week
        for day in range(1, 6):
            names = [l[:26].strip() for l in read(run / f"day{day}" / "games.txt")[:-1]]
            assert len(names) == len(set(names)), day
