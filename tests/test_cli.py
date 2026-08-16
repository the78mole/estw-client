import json

import pytest

from estw_client import cli
from estw_client.exceptions import EstwClientError


class FakeClient:
    """Stand-in for EstwClient so cmd_* functions can be tested without network."""

    def __init__(self, **data):
        self._data = data

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return None

    def list_requests(self):
        return self._data.get("requests", {})

    def list_request_workflows(self, opportunity_ids):
        self.requested_workflow_ids = opportunity_ids
        return self._data.get("workflows", {"results": []})

    @property
    def own_contact_id(self):
        return self._data.get("own_contact_id")

    def resolve_request_id(self, opportunity_number_or_id):
        self.resolved_from = opportunity_number_or_id
        return self._data.get("resolved_id", opportunity_number_or_id)

    def get_request(self, opportunity_id):
        self.requested_id = opportunity_id
        return self._data.get("request", {})

    def get_request_workflow(self, opportunity_id):
        self.requested_id = opportunity_id
        return self._data.get("workflow", {})

    def list_documents(self):
        return self._data.get("documents", {})


@pytest.fixture
def fake_client(monkeypatch):
    holder = {}

    def factory(args):
        return holder["client"]

    monkeypatch.setattr(cli, "_client", factory)

    def set_client(client):
        holder["client"] = client

    return set_client


def test_build_parser_defaults():
    args = cli.build_parser().parse_args(["requests"])
    assert args.json is False
    assert args.command == "requests"
    assert args.func is cli.cmd_requests


def test_build_parser_json_flag_before_command():
    args = cli.build_parser().parse_args(["-j", "request", "42"])
    assert args.json is True
    assert args.opportunity_id == "42"


_REQUESTS_RESPONSE = {
    "groups": [
        {
            "group": "estw-1234",
            "results": [
                {
                    "_id": "3f2a7c1e-0b4d-4e8a-9c6f-123456789abc",
                    "_schema": "opportunity",
                    "_title": "Erlangen, Musterweg 1",
                    "_created_at": "2026-08-10T20:35:16.680Z",
                    "opportunity_number": "ESTW-1234",
                    "customer": [
                        {"id": "installer-id", "_title": "Daniel Glaser"},
                        {"id": "customer-id", "_title": "Max Mustermann"},
                    ],
                }
            ],
        }
    ],
    "includes": {"active_workflow": {"3f2a7c1e-0b4d-4e8a-9c6f-123456789abc": {"status": "STARTED"}}},
}

_WORKFLOWS_RESPONSE = {
    "results": [
        {
            "entity_id": "3f2a7c1e-0b4d-4e8a-9c6f-123456789abc",
            "portal_workflows": [
                {
                    "tasks": [
                        {"name": "Pruefung", "status": "COMPLETED", "installer": {"label": "Antragsprüfung"}},
                        {"name": "NVP", "status": "PENDING", "installer": {"label": "Netzverträglichkeitsprüfung"}},
                    ]
                }
            ],
        }
    ]
}


def test_cmd_requests_human_readable(fake_client, capsys):
    fake_client(FakeClient(requests=_REQUESTS_RESPONSE, workflows=_WORKFLOWS_RESPONSE, own_contact_id="installer-id"))

    exit_code = cli.main(["requests"])

    out = capsys.readouterr().out
    assert exit_code == 0
    assert "ESTW-1234" in out
    assert "STARTED" in out
    assert "Musterweg" in out
    assert "Max Mustermann" in out
    assert "1/2 erledigt" in out
    assert "[x] Antragsprüfung" in out
    assert "[ ] Netzverträglichkeitsprüfung" in out


def test_cmd_requests_short_prints_one_line_per_request(fake_client, capsys):
    fake_client(FakeClient(requests=_REQUESTS_RESPONSE, workflows=_WORKFLOWS_RESPONSE, own_contact_id="installer-id"))

    cli.main(["requests", "-s"])

    out = capsys.readouterr().out.strip()
    assert len(out.splitlines()) == 1
    assert "ESTW-1234" in out
    assert "Max Mustermann" in out
    assert "1/2 erledigt" in out


def test_cmd_requests_json_returns_raw_response(fake_client, capsys):
    fake_client(FakeClient(requests={"groups": []}))

    exit_code = cli.main(["-j", "requests"])

    out = capsys.readouterr().out
    assert exit_code == 0
    assert json.loads(out) == {"groups": []}


def test_cmd_request_default_shows_entity(fake_client, capsys):
    client = FakeClient(request={"entity": {"_id": "42"}}, resolved_id="42")
    fake_client(client)

    cli.main(["request", "ESTW-1234"])

    assert client.resolved_from == "ESTW-1234"
    assert client.requested_id == "42"
    assert "_id: 42" in capsys.readouterr().out


def test_cmd_request_workflow_flag(fake_client, capsys):
    client = FakeClient(workflow={"portal_workflows": [{"status": "STARTED"}]})
    fake_client(client)

    cli.main(["request", "42", "-w"])

    assert "STARTED" in capsys.readouterr().out


def test_cmd_documents(fake_client, capsys):
    fake_client(FakeClient(documents={"results": [{"filename": "a.pdf"}]}))

    cli.main(["documents"])

    assert "a.pdf" in capsys.readouterr().out


def test_main_prints_error_and_returns_1_on_client_error(monkeypatch, capsys):
    def raise_error(args):
        raise EstwClientError("nicht eingeloggt")

    monkeypatch.setattr(cli, "_client", raise_error)

    exit_code = cli.main(["requests"])

    assert exit_code == 1
    assert "Fehler" in capsys.readouterr().err


def test_client_raises_without_cached_tokens(tmp_path, monkeypatch):
    from estw_client.tokens import TokenStore

    monkeypatch.setattr(cli, "TokenStore", lambda *_args: TokenStore(tmp_path / "tokens.json"))

    with pytest.raises(EstwClientError):
        cli._client(cli.build_parser().parse_args(["requests"]))


def test_relogin_raises_without_email(tmp_path, monkeypatch):
    from estw_client.tokens import TokenSet, TokenStore

    store = TokenStore(tmp_path / "tokens.json")
    store.save(TokenSet(access_token="x", refresh_token="r"))
    monkeypatch.setattr(cli, "TokenStore", lambda *_args: store)
    monkeypatch.delenv("ESTW_EMAIL", raising=False)
    monkeypatch.delenv("ESTW_PASSWORD", raising=False)

    client = cli._client(cli.build_parser().parse_args(["requests"]))
    with pytest.raises(EstwClientError):
        client._renew()
