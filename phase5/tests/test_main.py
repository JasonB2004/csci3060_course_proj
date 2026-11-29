"""Statement-coverage unit tests for main.py (main)."""

import os

import pytest

import main as backend_main
from conftest import DATA_DIR, buy_line, sell_line, user_line, write_file

END_ACCOUNTS = "END" + " " * 25
END_GAMES = "END" + " " * 46
END_COLLECTION = "END" + " " * 39


def run_main(monkeypatch, *args):
    monkeypatch.setattr("sys.argv", ["main.py", *args])
    backend_main.main()


def output_paths(tmp_path):
    return [str(tmp_path / name) for name in ("new_accounts.txt", "new_games.txt",
                                              "new_collection.txt")]


def data(name):
    return os.path.join(DATA_DIR, name)


class TestMain:
    def test_mn1_wrong_argument_count(self, monkeypatch, capsys):
        """MN-1: fewer than 7 file names prints the usage line and exits with 1."""
        with pytest.raises(SystemExit) as stopped:
            run_main(monkeypatch, "only_one.txt")
        assert stopped.value.code == 1
        assert capsys.readouterr().out.startswith("Usage: python3 main.py")

    def test_mn2_fatal_input_error(self, monkeypatch, capsys, tmp_path):
        """MN-2: a missing input file prints 'ERROR: <description> <file>' and exits with 1."""
        missing = str(tmp_path / "missing.txt")
        with pytest.raises(SystemExit) as stopped:
            run_main(monkeypatch, missing, data("old_accounts.txt"), data("old_games.txt"),
                     data("old_collection.txt"), *output_paths(tmp_path))
        assert stopped.value.code == 1
        assert capsys.readouterr().out == f"ERROR: Fatal: cannot open input file {missing}\n"
        assert not os.path.exists(output_paths(tmp_path)[0])

    def test_mn3_sample_day_matches_expected_files(self, monkeypatch, capsys, tmp_path):
        """MN-3: the sample day writes the expected new files and the five expected ERROR lines."""
        outputs = output_paths(tmp_path)
        run_main(monkeypatch, data("merged_transactions.txt"), data("old_accounts.txt"),
                 data("old_games.txt"), data("old_collection.txt"), *outputs)
        for actual, expected in zip(outputs, ("new_accounts.txt", "new_games.txt",
                                              "new_collection.txt")):
            assert open(actual).read() == open(data(expected)).read()
        assert capsys.readouterr().out.count("ERROR: Constraint:") == 5

    def test_mn4_buy_from_seller_deleted_earlier_does_not_crash(self, monkeypatch, capsys,
                                                                tmp_path):
        """MN-4 (F1, end to end): an admin deletes seller01 in one session; a later session
        buys from seller01. The run must finish and write all three files."""
        accounts = write_file(tmp_path / "old_accounts.txt", [
            "admin01         AA 000500.00", "buyer01         FS 000050.00",
            "seller01        SS 000020.00", END_ACCOUNTS])
        games = write_file(tmp_path / "old_games.txt", [
            "Hades                      seller01        025.00", END_GAMES])
        collection = write_file(tmp_path / "old_collection.txt", [END_COLLECTION])
        merged = write_file(tmp_path / "merged.txt", [
            user_line("02", "seller01", "SS", 20.0), user_line("00", "admin01", "AA", 500.0),
            buy_line("Hades", "seller01", "buyer01", 25.0), user_line("00", "buyer01", "FS", 25.0),
            user_line("00", "", "", 0.0)])
        outputs = output_paths(tmp_path)
        run_main(monkeypatch, merged, accounts, games, collection, *outputs)
        assert "user seller01 does not exist" in capsys.readouterr().out
        assert open(outputs[0]).read().splitlines() == [
            "admin01         AA 000500.00", "buyer01         FS 000050.00", END_ACCOUNTS]
        assert open(outputs[1]).read().splitlines() == [END_GAMES]

    def test_mn5_transactions_after_last_00_are_fatal(self, monkeypatch, capsys, tmp_path):
        """MN-5 (F7, end to end): a file whose last line isn't 00 stops with a fatal error
        instead of quietly losing the sell."""
        merged = write_file(tmp_path / "merged.txt", [
            user_line("00", "admin01", "AA", 500.0), sell_line("Portal", "admin01", 25.0)])
        with pytest.raises(SystemExit) as stopped:
            run_main(monkeypatch, merged, data("old_accounts.txt"), data("old_games.txt"),
                     data("old_collection.txt"), *output_paths(tmp_path))
        assert stopped.value.code == 1
        assert capsys.readouterr().out.startswith(
            "ERROR: Fatal: transactions after the last end of session (00) line in")

    def test_mn6_runs_as_a_script(self, tmp_path):
        """MN-6: 'python3 main.py ...' runs main() through the __main__ guard."""
        import runpy
        import sys
        from conftest import BACKEND_DIR
        outputs = output_paths(tmp_path)
        saved_argv = sys.argv
        sys.argv = ["main.py", data("merged_transactions.txt"), data("old_accounts.txt"),
                    data("old_games.txt"), data("old_collection.txt"), *outputs]
        try:
            runpy.run_path(os.path.join(BACKEND_DIR, "main.py"), run_name="__main__")
        finally:
            sys.argv = saved_argv
        assert open(outputs[0]).read() == open(data("new_accounts.txt")).read()
