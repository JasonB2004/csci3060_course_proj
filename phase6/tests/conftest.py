"""Shared fixtures and helpers for the Phase 5 Back End unit tests.

pytest.ini puts ../backend on sys.path, so tests import the modules the
same way main.py does (``from records import User``). The extra insert
below keeps that working when PyCharm runs a single test file directly.
"""

import os
import sys

import pytest

BACKEND_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backend")
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from records import CollectionEntry, Game, Session, Transaction, User  # noqa: E402


def user_line(code, username, user_type, credit):
    """Build a 00/01/02/06 transaction line the way Front End C writes it."""
    return f"{code} {username:<15} {user_type:<2} {credit:09.2f}"


def sell_line(game, seller, price):
    """Build a 03 transaction line."""
    return f"03 {game:<26} {seller:<15} {price:06.2f}"


def buy_line(game, seller, buyer, price):
    """Build a 04 transaction line."""
    return f"04 {game:<26} {seller:<15} {buyer:<15} {price:06.2f}"


def refund_line(buyer, seller, credit):
    """Build a 05 transaction line."""
    return f"05 {buyer:<15} {seller:<15} {credit:09.2f}"


def make_txn(code, **fields):
    """Build a Transaction directly, without going through the parser."""
    transaction = Transaction(code, fields.pop("line", f"{code} <test line>"))
    for name, value in fields.items():
        setattr(transaction, name, value)
    return transaction


def make_session(actor_type, *transactions):
    """Build a Session whose closing 00 line has the given actor type."""
    end = make_txn("00", username="actor", user_type=actor_type)
    return Session(list(transactions) + [end])


@pytest.fixture
def users():
    """A small account set with one user of every type."""
    return {
        "admin01": User("admin01", "AA", 500.0),
        "manager01": User("manager01", "AM", 100.0),
        "fulluser": User("fulluser", "FS", 50.0),
        "seller01": User("seller01", "SS", 20.0),
        "buyer01": User("buyer01", "BS", 30.0),
    }


@pytest.fixture
def games():
    return [Game("Celeste", "seller01", 19.99), Game("Hades", "fulluser", 24.99)]


@pytest.fixture
def collection():
    return [CollectionEntry("Hades", "admin01")]


@pytest.fixture
def write_file(tmp_path):
    """Write text to a temp file and return its path as a string."""
    def _write(name, text):
        path = tmp_path / name
        path.write_text(text)
        return str(path)
    return _write
