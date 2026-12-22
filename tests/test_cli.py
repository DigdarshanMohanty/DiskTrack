import sys

import pytest

from disktrack import __main__ as cli
from disktrack import storage


@pytest.fixture
def run_cli(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(storage, "DB_PATH", tmp_path / "history" / "snapshots.db")

    def run(*args, exit_code=0):
        monkeypatch.setattr(sys, "argv", ["disktrack", *args])
        if exit_code:
            with pytest.raises(SystemExit) as error:
                cli.main()
            assert error.value.code == exit_code
            output = capsys.readouterr()
            assert not output.out
            return output.err
        cli.main()
        output = capsys.readouterr()
        assert not output.err
        return output.out

    return run


def test_scan_and_latest_diff(run_cli, tmp_path, monkeypatch):
    folder = tmp_path / "practice"
    folder.mkdir()
    file = folder / "a.txt"
    file.write_bytes(b"hello")
    assert run_cli("scan", "practice") == "Saved scan #1 for practice\n"
    file.write_bytes(b"helloXYZ")
    assert run_cli("scan", "practice") == "Saved scan #2 for practice\n"

    with monkeypatch.context() as patch:
        patch.setattr(cli, "take_snapshot", lambda _: pytest.fail("diff scanned"))
        patch.setattr(cli, "save_snapshot", lambda *_: pytest.fail("diff saved"))
        expected = "Grew (1)\n  a.txt  5 → 8 bytes (+3)\n"
        assert run_cli("diff", str(folder)) == expected
        assert run_cli("diff", "./practice") == expected
        assert run_cli("diff", "1", "2") == expected

    assert run_cli("scan", "practice") == "Saved scan #3 for practice\n"
    assert run_cli("diff", "practice") == "No changes.\n"


def test_diff_uses_only_saved_history_for_resolved_root(run_cli, tmp_path):
    folder = tmp_path / "practice"
    folder.mkdir()
    storage.save_snapshot("practice", {"a": 12, "old": 7, "same": 1})
    storage.save_snapshot("other", {"b": 2})
    storage.save_snapshot("practice", {"a": 4, "logs/new": 0, "same": 1})
    storage.save_snapshot("other", {"b": 3})
    folder.rmdir()

    assert run_cli("diff", "./practice") == (
        "Shrank (1)\n  a  12 → 4 bytes (-8)\n"
        "Added (1)\n  logs/new  0 bytes\n"
        "Removed (1)\n  old  7 bytes\n"
    )
    assert "same folder" in run_cli("diff", "1", "2", exit_code=1)


def test_diff_requires_two_scans_for_this_folder(run_cli):
    error = run_cli("diff", "practice", exit_code=1)
    assert "at least two saved scans" in error
    assert "Found 0" in error
    assert not storage.DB_PATH.exists()

    storage.save_snapshot("other", {})
    storage.save_snapshot("practice", {})
    error = run_cli("diff", "practice", exit_code=1)
    assert "at least two saved scans" in error
    assert "Found 1" in error
