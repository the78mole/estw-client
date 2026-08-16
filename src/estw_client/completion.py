"""Shell completion for the `estw` CLI, powered by `argcomplete`.

`estw completion <shell>` prints the activation snippet for that shell -
generated on the fly from the actual argparse structure (`build_parser()`
in `cli.py`), so it's always in sync with whatever commands actually exist.
No hand-written/hardcoded completion script to keep updated.

`estw completion install` writes an `eval "$(estw completion <shell>)"`
line into the appropriate shell rc file (idempotent - checks for the
marker comment first).
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import argcomplete

_MARKER = "# estw shell completion"
_EVAL_SHELL_RC_FILES = {
    "bash": Path.home() / ".bashrc",
    "zsh": Path.home() / ".zshrc",
}


def _detect_shell() -> str:
    return Path(os.environ.get("SHELL", "/bin/bash")).name


def cmd_bash(args: argparse.Namespace) -> None:
    print(argcomplete.shellcode(["estw"], shell="bash"))


def cmd_zsh(args: argparse.Namespace) -> None:
    print(argcomplete.shellcode(["estw"], shell="zsh"))


def cmd_fish(args: argparse.Namespace) -> None:
    print(argcomplete.shellcode(["estw"], shell="fish"))


def cmd_install(args: argparse.Namespace) -> None:
    shell = args.shell or _detect_shell()
    if shell not in _EVAL_SHELL_RC_FILES:
        print(
            f"Automatische Installation fuer '{shell}' wird nicht unterstuetzt (nur bash/zsh).\n"
            f"Fuehre 'estw completion {shell}' aus und binde die Ausgabe manuell "
            "in deine Shell-Konfiguration ein.",
            file=sys.stderr,
        )
        raise SystemExit(1)

    rc_path = _EVAL_SHELL_RC_FILES[shell]
    existing = rc_path.read_text() if rc_path.exists() else ""
    if _MARKER in existing:
        print(f"Completion ist bereits in {rc_path} eingetragen.")
        return

    line = f'eval "$(estw completion {shell})"'
    with rc_path.open("a") as f:
        f.write(f"\n{_MARKER}\n{line}\n")
    print(f"Completion-Zeile zu {rc_path} hinzugefuegt. Neue Shell starten oder 'source {rc_path}' ausfuehren.")


def register(subparsers: argparse._SubParsersAction) -> None:
    """Add the `completion` command (and its own sub-subcommands) to `subparsers`."""
    comp_parser = subparsers.add_parser("completion", help="Shell-Autovervollstaendigung generieren/installieren")
    comp_sub = comp_parser.add_subparsers(dest="completion_command", required=True)

    comp_sub.add_parser(
        "bash", help="Bash-Completion-Skript ausgeben", description="Bash-Completion-Skript ausgeben"
    ).set_defaults(func=cmd_bash)
    comp_sub.add_parser(
        "zsh", help="Zsh-Completion-Skript ausgeben", description="Zsh-Completion-Skript ausgeben"
    ).set_defaults(func=cmd_zsh)
    comp_sub.add_parser(
        "fish", help="Fish-Completion-Skript ausgeben", description="Fish-Completion-Skript ausgeben"
    ).set_defaults(func=cmd_fish)

    p = comp_sub.add_parser(
        "install",
        help="Completion automatisch in die Shell-Konfiguration eintragen (bash/zsh)",
        description="Completion automatisch in die Shell-Konfiguration eintragen (bash/zsh)",
    )
    p.add_argument("--shell", choices=["bash", "zsh"], help="Shell explizit angeben (Default: aus $SHELL erkannt)")
    p.set_defaults(func=cmd_install)
