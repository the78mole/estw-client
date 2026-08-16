"""Example: log in and list current requests ("Anträge").

Credentials are read from environment variables so this script stays
decoupled from any particular secret store. Populate them however you like,
e.g. from OpenBao:

    export ESTW_EMAIL=$(bao kv get -field=username secret/estw-inst-portal)
    export ESTW_PASSWORD=$(bao kv get -field=password secret/estw-inst-portal)
    uv run python examples/list_requests.py
"""

from __future__ import annotations

import os

from estw_client.auth import login
from estw_client.client import TOKEN_PATH, EstwClient
from estw_client.tokens import TokenSet, TokenStore


def main() -> None:
    email = os.environ["ESTW_EMAIL"]
    password = os.environ["ESTW_PASSWORD"]

    store = TokenStore(TOKEN_PATH)
    tokens = store.load()
    if tokens is None or tokens.is_expired:
        tokens = login(email, password)
        store.save(tokens)

    def relogin(_expired: TokenSet) -> TokenSet:
        return login(email, password)

    with EstwClient(tokens, on_token_expired=relogin, token_store=store) as client:
        for group in client.list_requests()["groups"]:
            for request in group["results"]:
                print(request["opportunity_number"], "-", request["_title"])


if __name__ == "__main__":
    main()
