"""`um win launch <exe>` must start the game in the exe's own folder (games open their data files relative to
the working directory; Tomb Raider: Legend dies with "Failed to open BIGFILE.000" otherwise) — and must not
go through cmd.exe, which re-parsed `&` and friends as command separators."""
import pytest

from um import win


class FakePopen:
    made = []

    def __init__(self, cmd, **kw):
        self.cmd = cmd
        self.kw = kw
        FakePopen.made.append((cmd, kw))


def test_launch_exe_starts_in_its_own_folder(monkeypatch):
    FakePopen.made = []
    monkeypatch.setattr(win.subprocess, "Popen", FakePopen)
    monkeypatch.setattr(win, "is_windows", lambda: True)
    monkeypatch.setattr(win, "to_win", lambda p: p)
    win.launch(r"A:\Games\Foo\foo.exe", ["-windowed"])
    assert len(FakePopen.made) == 1
    cmd, kw = FakePopen.made[0]
    assert cmd == [r"A:\Games\Foo\foo.exe", "-windowed"]
    assert kw["cwd"] == r"A:\Games\Foo"


def test_launch_exe_path_with_meta_characters_is_passed_verbatim(monkeypatch):
    """`A&B` used to re-parse as a command separator under cmd /c start."""
    FakePopen.made = []
    monkeypatch.setattr(win.subprocess, "Popen", FakePopen)
    monkeypatch.setattr(win, "is_windows", lambda: True)
    monkeypatch.setattr(win, "to_win", lambda p: p)
    win.launch(r"A:\Games\A&B\game.exe", ["-windowed", "fullscreen & notes.txt"])
    cmd, kw = FakePopen.made[0]
    assert cmd == [r"A:\Games\A&B\game.exe", "-windowed", "fullscreen & notes.txt"]
    assert kw["cwd"] == r"A:\Games\A&B"


def test_launch_exe_reports_a_missing_file(monkeypatch):
    def boom(*a, **kw):
        raise FileNotFoundError(r"A:\Games\Foo\foo.exe")

    monkeypatch.setattr(win.subprocess, "Popen", boom)
    monkeypatch.setattr(win, "is_windows", lambda: True)
    monkeypatch.setattr(win, "to_win", lambda p: p)
    try:
        win.launch(r"A:\Games\Foo\foo.exe", [])
    except SystemExit as e:
        assert "could not launch" in str(e) or e.code == 1
    else:
        raise AssertionError("a missing exe must die with a message, not a traceback")


def test_launch_under_wsl_uses_the_linux_path_and_parent(monkeypatch):
    FakePopen.made = []
    monkeypatch.setattr(win.subprocess, "Popen", FakePopen)
    monkeypatch.setattr(win, "is_windows", lambda: False)
    monkeypatch.setattr(win, "is_wsl", lambda: True)
    monkeypatch.setattr(win, "to_posix", lambda p: "/mnt/c/Games/Foo/foo.exe")
    win.launch(r"C:\Games\Foo\foo.exe", ["-windowed"])
    cmd, kw = FakePopen.made[0]
    assert cmd == ["/mnt/c/Games/Foo/foo.exe", "-windowed"]
    assert kw["cwd"] == "/mnt/c/Games/Foo"


def test_launch_steam_url_has_no_directory(monkeypatch):
    calls = []

    def run(cmd, **kw):
        calls.append(cmd)
        return win.subprocess.CompletedProcess(cmd, 0, b"", b"")

    monkeypatch.setattr(win.subprocess, "run", run)
    monkeypatch.setattr(win, "is_windows", lambda: False)   # otherwise this calls the real os.startfile / ShellExecute
    monkeypatch.setattr(win, "is_wsl", lambda: True)
    win.launch("105600", [], steam=True)
    assert calls and "/D" not in calls[0]
    assert calls[0][-1].startswith("steam://")


def test_launch_steam_refuses_a_non_numeric_or_empty_appid(monkeypatch, capsys):
    calls = []
    monkeypatch.setattr(win.subprocess, "run", lambda *a, **kw: calls.append(a))
    monkeypatch.setattr(win, "is_windows", lambda: False)
    monkeypatch.setattr(win, "is_wsl", lambda: True)
    for target in ("", "0", "-1", "105600/../../x", "105600 & calc", "105600\nwhoami"):
        with pytest.raises(SystemExit):
            win.launch(target, [], steam=True)
    assert "appid" in capsys.readouterr().err
    assert calls == []


def test_launch_outside_windows_and_wsl_is_rejected_before_spawning(monkeypatch, capsys):
    calls = []
    monkeypatch.setattr(win.subprocess, "Popen", lambda *a, **kw: calls.append(a))
    monkeypatch.setattr(win, "is_windows", lambda: False)
    monkeypatch.setattr(win, "is_wsl", lambda: False)
    with pytest.raises(SystemExit):
        win.launch("game.exe", [])
    assert "Windows games" in capsys.readouterr().err
    assert calls == []


def test_launch_steam_reports_a_failed_wsl_interop_call(monkeypatch, capsys):
    monkeypatch.setattr(win, "is_windows", lambda: False)
    monkeypatch.setattr(win, "is_wsl", lambda: True)
    monkeypatch.setattr(win.subprocess, "run", lambda cmd, **kw:
                        win.subprocess.CompletedProcess(cmd, 1, b"", b"cmd.exe not found"))
    with pytest.raises(SystemExit):
        win.launch("105600", [], steam=True)
    assert "could not launch Steam" in capsys.readouterr().err
