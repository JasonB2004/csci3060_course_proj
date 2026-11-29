"""Statement coverage for main.py: main() and the script entry point."""

import os
import runpy
import sys

import pytest

import main as backend_main

BACKEND_DIR = os.path.dirname(os.path.abspath(backend_main.__file__))
SAMPLE_IN = os.path.join(BACKEND_DIR, "sample_input")
SAMPLE_OUT = os.path.join(BACKEND_DIR, "sample_output")
OUTPUT_NAMES = ["new_accounts.txt", "new_games.txt", "new_collection.txt"]


def sample_argv(out_dir):
    """argv for a full run on the sample inputs, writing into out_dir."""
    inputs = [os.path.join(SAMPLE_IN, name) for name in
              ["merged_transactions.txt", "old_accounts.txt", "old_games.txt", "old_collection.txt"]]
    outputs = [str(out_dir / name) for name in OUTPUT_NAMES]
    return ["main.py"] + inputs + outputs


class TestMain:
    """Method: main (statement coverage: usage branch, fatal-error branch, normal run)."""

    def test_mn_01_wrong_argument_count_prints_usage(self, monkeypatch, capsys):
        """MN-01: fewer than 7 file arguments prints the usage line and exits with 1."""
        monkeypatch.setattr(sys, "argv", ["main.py", "only_one.txt"])
        with pytest.raises(SystemExit) as info:
            backend_main.main()
        assert info.value.code == 1
        assert capsys.readouterr().out.startswith("Usage: python3 main.py")

    def test_mn_02_fatal_input_error_stops(self, monkeypatch, capsys, tmp_path):
        """MN-02: a missing input file prints 'ERROR: <description> <file>' and exits with 1."""
        argv = sample_argv(tmp_path)
        argv[2] = str(tmp_path / "missing_accounts.txt")
        monkeypatch.setattr(sys, "argv", argv)
        with pytest.raises(SystemExit) as info:
            backend_main.main()
        assert info.value.code == 1
        assert capsys.readouterr().out == \
            f"ERROR: Fatal: cannot open input file {argv[2]}\n"
        assert not (tmp_path / "new_accounts.txt").exists()

    def test_mn_03_full_run_matches_expected_output(self, monkeypatch, capsys, tmp_path):
        """MN-03: the sample day produces the expected three output files."""
        monkeypatch.setattr(sys, "argv", sample_argv(tmp_path))
        backend_main.main()
        for name in OUTPUT_NAMES:
            with open(os.path.join(SAMPLE_OUT, name)) as expected:
                assert (tmp_path / name).read_text() == expected.read(), name
        assert "ERROR:" in capsys.readouterr().out   # the sample day includes rejected transactions


class TestScriptEntryPoint:
    """Module statement: if __name__ == "__main__": main() (statement coverage)."""

    def test_mn_04_runs_as_script(self, monkeypatch, tmp_path):
        """MN-04: running main.py as a script calls main() and writes the outputs."""
        monkeypatch.setattr(sys, "argv", sample_argv(tmp_path))
        runpy.run_path(backend_main.__file__, run_name="__main__")
        assert (tmp_path / "new_accounts.txt").exists()
