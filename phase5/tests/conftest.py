"""Shared setup for the Phase 5 Back End unit tests.

Puts the Back End source folder on the import path so the tests can
``import file_format`` etc. the same way main.py does. By default that is
``phase5/backend``; set the BACKEND_DIR environment variable to run the same
tests against another copy (Run 1 of the test report used ``phase4/backend``).
"""

import os
import sys

import pytest

TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(TESTS_DIR, "data")
BACKEND_DIR = os.path.abspath(
    os.environ.get("BACKEND_DIR", os.path.join(TESTS_DIR, "..", "backend")))
sys.path.insert(0, BACKEND_DIR)

from records import CollectionEntry, Game, Transaction, User  # noqa: E402


# ---------- line builders (same layouts Front End C writes) ----------

def user_line(code, username, user_type, credit):
    """A 00/01/02/06 transaction line."""
    return f"{code} {username:<15} {user_type:<2} {credit:09.2f}"


def refund_line(buyer, seller, amount):
    """A 05 transaction line."""
    return f"05 {buyer:<15} {seller:<15} {amount:09.2f}"


def sell_line(game, seller, price):
    """A 03 transaction line."""
    return f"03 {game:<26} {seller:<15} {price:06.2f}"


def buy_line(game, seller, buyer, price):
    """A 04 transaction line."""
    return f"04 {game:<26} {seller:<15} {buyer:<15} {price:06.2f}"


def write_file(path, lines):
    """Write lines to a file, one per line, and return its path as a string."""
    path.write_text("".join(line + "\n" for line in lines))
    return str(path)


# ---------- Transaction builders for the processor tests ----------

def make_transaction(code, line="", **fields):
    """Build a Transaction directly, without going through the parser."""
    transaction = Transaction(code, line or f"{code} (test line)")
    for name, value in fields.items():
        setattr(transaction, name, value)
    return transaction


def create(username, user_type, amount=0.0):
    return make_transaction("01", user_line("01", username, user_type, amount),
                            username=username, user_type=user_type, amount=amount)


def delete(username, user_type="FS"):
    return make_transaction("02", user_line("02", username, user_type, 0.0),
                            username=username, user_type=user_type)


def sell(game, seller, price):
    return make_transaction("03", sell_line(game, seller, price),
                            game_name=game, seller=seller, amount=price)


def buy(game, seller, buyer, price):
    return make_transaction("04", buy_line(game, seller, buyer, price),
                            game_name=game, seller=seller, buyer=buyer, amount=price)


def refund(buyer, seller, amount):
    return make_transaction("05", refund_line(buyer, seller, amount),
                            buyer=buyer, seller=seller, amount=amount)


def add_credit(username, new_total, user_type="FS"):
    return make_transaction("06", user_line("06", username, user_type, new_total),
                            username=username, user_type=user_type, amount=new_total)


def end_of_session(username, user_type, credit=0.0):
    return make_transaction("00", user_line("00", username, user_type, credit),
                            username=username, user_type=user_type, amount=credit)


# ---------- fixtures ----------

@pytest.fixture
def processor():
    """A TransactionProcessor over a small known set of users, games and collection.

    users:      admin01 AA 500.00, manager01 AM 100.00, buyer01 FS 50.00, seller01 SS 20.00
    games:      Hades (seller01, 25.00)
    collection: Celeste owned by buyer01
    The actor starts as an admin (AA).
    """
    from transaction_processor import TransactionProcessor
    users = {
        "admin01": User("admin01", "AA", 500.0),
        "manager01": User("manager01", "AM", 100.0),
        "buyer01": User("buyer01", "FS", 50.0),
        "seller01": User("seller01", "SS", 20.0),
    }
    games = [Game("Hades", "seller01", 25.0)]
    collection = [CollectionEntry("Celeste", "buyer01")]
    tp = TransactionProcessor(users, games, collection)
    tp.actor_type = "AA"
    return tp
