"""Command-line interface for estw-client.

    estw login
    estw requests
    estw requests -s
    estw -j requests
    estw request ESTW-1234
    estw request 3f2a7c1e-0b4d-4e8a-9c6f-123456789abc
    estw documents

`-j`/`--json` is a top-level flag (before the command), applies uniformly:
`estw -j requests`, not `estw requests -j`.

`ESTW_EMAIL`/`ESTW_PASSWORD` are auto-loaded from a `.env` file (searched
for from the current directory upward) via `python-dotenv`, same as if
you'd exported them yourself - variables already set in the environment
take precedence over the `.env` file, not the other way round.
"""

from __future__ import annotations

import argparse
import getpass
import os
import sys

import argcomplete
from dotenv import load_dotenv

from estw_client import completion
from estw_client.auth import login as cognito_login
from estw_client.auth import refresh as cognito_refresh
from estw_client.client import TOKEN_PATH, EstwClient
from estw_client.exceptions import EstwClientError
from estw_client.formatting import flatten_requests, format_result, render_requests
from estw_client.tokens import TokenSet, TokenStore


def _credentials() -> tuple[str, str]:
    email = os.environ.get("ESTW_EMAIL") or input("E-Mail: ")
    password = os.environ.get("ESTW_PASSWORD") or getpass.getpass("Passwort: ")
    return email, password


def _client(args: argparse.Namespace) -> EstwClient:
    store = TokenStore(TOKEN_PATH)
    tokens = store.load()
    if tokens is None:
        raise EstwClientError("Nicht eingeloggt - zuerst 'estw login' ausfuehren.")

    email = os.environ.get("ESTW_EMAIL")

    def relogin(_expired: TokenSet) -> TokenSet:
        if email is None:
            raise EstwClientError("Token abgelaufen und ESTW_EMAIL nicht gesetzt - 'estw login' erneut ausfuehren.")
        password = os.environ.get("ESTW_PASSWORD")
        if password:
            return cognito_login(email, password)
        return cognito_refresh(tokens, username=email)

    return EstwClient(tokens, on_token_expired=relogin, token_store=store)


def _print(args: argparse.Namespace, data: object) -> None:
    if args.json:
        import json

        print(json.dumps(data, indent=2, ensure_ascii=False))
    else:
        print(format_result(data))


def cmd_login(args: argparse.Namespace) -> None:
    email, password = _credentials()
    tokens = cognito_login(email, password)
    TokenStore(TOKEN_PATH).save(tokens)
    print("Login erfolgreich.")


def cmd_requests(args: argparse.Namespace) -> None:
    with _client(args) as client:
        data = client.list_requests()

        if args.json:
            _print(args, data)
            return

        ids = [item["_id"] for group in data.get("groups", []) for item in group.get("results", [])]
        workflows = client.list_request_workflows(ids) if ids else None
        own_contact_id = client.own_contact_id

    items = flatten_requests(data, workflows=workflows, own_contact_id=own_contact_id)
    print(render_requests(items, short=args.short))


def cmd_request(args: argparse.Namespace) -> None:
    with _client(args) as client:
        opportunity_id = client.resolve_request_id(args.opportunity_id)
        if args.workflow:
            _print(args, client.get_request_workflow(opportunity_id))
        else:
            _print(args, client.get_request(opportunity_id))


def cmd_documents(args: argparse.Namespace) -> None:
    with _client(args) as client:
        _print(args, client.list_documents())


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="estw",
        description="CLI fuer das inoffizielle ESTW Installateurportal.",
    )
    parser.add_argument("-j", "--json", action="store_true", help="JSON statt menschenlesbarem Text ausgeben")

    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("login", help="Einloggen und Token cachen").set_defaults(func=cmd_login)

    p = subparsers.add_parser("requests", help="Eigene Antraege auflisten")
    p.add_argument(
        "-s",
        "--short",
        action="store_true",
        help="Nur die Kopfzeile pro Antrag ausgeben (wirkt nur auf die Textausgabe, nicht auf -j/--json)",
    )
    p.set_defaults(func=cmd_requests)

    p = subparsers.add_parser("request", help="Einen einzelnen Antrag anzeigen")
    p.add_argument(
        "opportunity_id",
        help="Vorgangsnummer wie in der Web-Oberflaeche (z.B. ESTW-1234) oder Opportunity-UUID",
    )
    p.add_argument("-w", "--workflow", action="store_true", help="Prozess-/Workflow-Status statt Stammdaten anzeigen")
    p.set_defaults(func=cmd_request)

    subparsers.add_parser("documents", help="Eigene Dokumente auflisten").set_defaults(func=cmd_documents)

    completion.register(subparsers)

    return parser


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    parser = build_parser()
    argcomplete.autocomplete(parser, always_complete_options=False)
    args = parser.parse_args(argv)
    try:
        args.func(args)
    except EstwClientError as exc:
        print(f"Fehler: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
