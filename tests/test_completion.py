import pytest

from estw_client import completion


def test_detect_shell_reads_basename_of_shell_env(monkeypatch):
    monkeypatch.setenv("SHELL", "/usr/bin/zsh")
    assert completion._detect_shell() == "zsh"


def test_detect_shell_defaults_to_bash_when_unset(monkeypatch):
    monkeypatch.delenv("SHELL", raising=False)
    assert completion._detect_shell() == "bash"


@pytest.mark.parametrize(
    ("cmd", "shell"), [(completion.cmd_bash, "bash"), (completion.cmd_zsh, "zsh"), (completion.cmd_fish, "fish")]
)
def test_cmd_prints_shellcode_for_correct_shell(cmd, shell, monkeypatch, capsys):
    calls = []

    def fake_shellcode(executables, shell):
        calls.append((executables, shell))
        return f"# {shell} script"

    monkeypatch.setattr(completion.argcomplete, "shellcode", fake_shellcode)

    cmd(None)

    assert calls == [(["estw"], shell)]
    assert f"# {shell} script" in capsys.readouterr().out


def test_cmd_install_writes_eval_line_for_bash(tmp_path, monkeypatch, capsys):
    rc_path = tmp_path / ".bashrc"
    monkeypatch.setitem(completion._EVAL_SHELL_RC_FILES, "bash", rc_path)

    args = type("Args", (), {"shell": "bash"})()
    completion.cmd_install(args)

    content = rc_path.read_text()
    assert completion._MARKER in content
    assert 'eval "$(estw completion bash)"' in content
    assert "hinzugefuegt" in capsys.readouterr().out


def test_cmd_install_is_idempotent(tmp_path, monkeypatch, capsys):
    rc_path = tmp_path / ".zshrc"
    monkeypatch.setitem(completion._EVAL_SHELL_RC_FILES, "zsh", rc_path)
    args = type("Args", (), {"shell": "zsh"})()

    completion.cmd_install(args)
    first_content = rc_path.read_text()
    completion.cmd_install(args)
    second_content = rc_path.read_text()

    assert first_content == second_content
    assert "bereits" in capsys.readouterr().out


def test_cmd_install_detects_shell_from_env_when_not_given(tmp_path, monkeypatch):
    rc_path = tmp_path / ".bashrc"
    monkeypatch.setitem(completion._EVAL_SHELL_RC_FILES, "bash", rc_path)
    monkeypatch.setenv("SHELL", "/bin/bash")
    args = type("Args", (), {"shell": None})()

    completion.cmd_install(args)

    assert rc_path.exists()


def test_cmd_install_rejects_unsupported_shell(capsys):
    args = type("Args", (), {"shell": "fish"})()

    with pytest.raises(SystemExit):
        completion.cmd_install(args)

    assert "nicht unterstuetzt" in capsys.readouterr().err


def test_register_adds_completion_subcommand():
    import argparse

    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="service", required=True)
    completion.register(subparsers)

    args = parser.parse_args(["completion", "bash"])
    assert args.func is completion.cmd_bash

    args = parser.parse_args(["completion", "install", "--shell", "zsh"])
    assert args.func is completion.cmd_install
    assert args.shell == "zsh"
