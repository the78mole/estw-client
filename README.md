# estw-client

[![Release](https://github.com/the78mole/estw-client/actions/workflows/release.yml/badge.svg)](https://github.com/the78mole/estw-client/actions/workflows/release.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)
[![Renovate](https://img.shields.io/badge/renovate-enabled-brightgreen.svg)](https://renovatebot.com)
[![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)

Inoffizieller Python-Client für das ESTW (Erlanger Stadtwerke)
Installateurportal - reverse-engineered, nicht von ESTW unterstützt oder
autorisiert. Nutzung auf eigene Verantwortung und nur mit einem eigenen,
berechtigten Account.

Anders als z.B. bei Bayernwerk (siehe
[bayernwerk-client](https://github.com/the78mole/bayernwerk-client)) hat ESTW
nur ein einziges, einheitliches Installateurportal statt getrennter
Portale/Zugangsdaten. Technisch handelt es sich um ein
[epilot](https://www.epilot.de/) Customer-Portal
(`installateurportal2-erlangen.ecp.epilot.io`), REST-Backend unter
`customer-portal-api.sls.epilot.io`.

## Warum kein Browser fürs Login noetig ist

Anders als Bayernwerk (Salesforce Aura hinter einer Cloudflare-JS-Challenge,
daher dort Playwright noetig) authentifiziert sich das ESTW-Portal direkt
gegen einen **AWS-Cognito-User-Pool** mit dem Standard-`USER_SRP_AUTH`-Flow
(bestaetigt durch Analyse des Frontend-Bundles). Das ist ein gut
dokumentiertes, reines HTTPS-Protokoll - [`pycognito`](https://github.com/pvizeli/pycognito)
implementiert die SRP-Mathematik auf Basis von `boto3`, sodass **kein**
echter Browser noetig ist, auch nicht einmalig. `estw login` ist daher ein
paar Zeilen `pycognito`-Code, kein Playwright.

Mandanten-/Organisationskontext (`org_id`, `portal_id`,
`contact_entity_id`, ...) steckt direkt in den Custom Claims des
Cognito-**id_token** - das Backend braucht daher keinen separaten
Tenant-Header/Parameter, nur `Authorization: Bearer <id_token>`.

## Zugangsdaten

Der `login`-Befehl (und der automatische Re-Login bei abgelaufenem Token)
liest die Zugangsdaten aus zwei Umgebungsvariablen:

```bash
export ESTW_EMAIL="deine@email.de"
export ESTW_PASSWORD="dein-passwort"
```

Sind sie nicht gesetzt, fragt `estw login` interaktiv danach (E-Mail per
`input()`, Passwort per `getpass` - landet nicht in der Shell-History).

**Aus einer `.env`-Datei laden**, statt die Zugangsdaten in jeder Shell neu
zu exportieren: `estw` lädt beim Start automatisch eine `.env` aus dem
aktuellen (oder einem übergeordneten) Verzeichnis, via
[`python-dotenv`](https://github.com/theskumar/python-dotenv). Bereits
gesetzte Umgebungsvariablen haben immer Vorrang vor der `.env`-Datei.

```bash
# .env (liegt bereits in .gitignore - nie committen!)
ESTW_EMAIL=deine@email.de
ESTW_PASSWORD=dein-passwort
```

Die gecachten *Tokens* (nicht die Zugangsdaten selbst) landen danach lokal
unter `~/.cache/estw-client/tokens.json`, mit restriktiven Dateirechten
(`chmod 600`).

## Installation

```bash
uv add estw-client
```

## CLI

| Befehl | Beschreibung |
|---|---|
| `login` | Einmalig einloggen (E-Mail/Passwort, kein Browser) und Token cachen. Noetig bevor irgendein anderer Befehl funktioniert. |
| `requests [-s]` | Eigene Antraege ("Meine aktuellen Anträge") auflisten - ein Absatz pro Antrag mit Kopfzeile (Status, Datum, Vorgangsnummer, Anschlussnehmer, Titel/Adresse, Fortschritt als `erledigt/gesamt`) und darunter der Aufgaben-Checkliste (`[x]`/`[ ] Aufgabenname`) sowie der `_id`. `-s`/`--short` gibt nur die Kopfzeile aus, eine pro Zeile, ohne Checkliste (wirkt nicht auf `-j`). |
| `request ID` | Stammdaten eines einzelnen Antrags (Journey-Daten, Kunde, Adresse, ...). `ID` ist entweder die Vorgangsnummer wie im Portal (`ESTW-1234`) oder die Opportunity-UUID. |
| `request ID -w` | Prozess-/Workflow-Status des Antrags (Pruefschritte, Status je Schritt). |
| `documents` | Eigene Dokumente auflisten (hochgeladene + vom Netzbetreiber bereitgestellte), inkl. zeitlich begrenzter Download-URL je Dokument. |

```bash
estw login
estw requests
estw requests -s   # nur Kopfzeile, eine pro Zeile
estw -j requests   # JSON statt menschenlesbarer Ausgabe (unveraendertes API-Ergebnis)
estw request ESTW-1234 -w
estw documents
```

`-j`/`--json` ist ein globales Flag *vor* dem Kommando.

### Shell-Completion

```bash
estw completion install
```

Siehe [bayernwerk-client](https://github.com/the78mole/bayernwerk-client) fuer
Details zum Mechanismus (`argcomplete`, identisch implementiert).

## Verwendung als Library

```python
from estw_client.auth import login
from estw_client.client import TOKEN_PATH, EstwClient
from estw_client.tokens import TokenStore

store = TokenStore(TOKEN_PATH)
tokens = store.load()
if tokens is None or tokens.is_expired:
    tokens = login("email@example.com", "passwort")
    store.save(tokens)

with EstwClient(tokens, token_store=store) as client:
    for group in client.list_requests()["groups"]:
        for request in group["results"]:
            print(request["opportunity_number"], request["_title"])
```

Siehe [`examples/list_requests.py`](examples/list_requests.py) fuer ein
vollstaendiges Beispiel inklusive automatischem Re-Login bei abgelaufenem
Token.

## API-Oberflaeche

Das Backend (`customer-portal-api.sls.epilot.io/v2/portal/...`) ist die
generische epilot-Customer-Portal-API: zwei generische Endpunkte
(`entity:search`, `entity:get`), parametrisiert per epilot-Entity-*Schema*
(`opportunity` fuer "Antraege", `file` fuer "Dokumente", `portal_user` fuers
eigene Profil, ...), decken praktisch alles ab, was das Portal-Frontend tut.
`EstwClient` bildet das mit generischen Methoden plus ein paar
Convenience-Wrappern fuer die tatsaechlich genutzten Schemas ab:

- `search_entities(slug, **body)` / `get_entity(slug, entity_id, **body)` -
  generische Escape-Hatches fuer jedes weitere Schema.
- `list_requests()`, `get_request(id)`, `get_request_workflow(id)`,
  `list_request_workflows(ids)` - Antraege (`opportunity`).
- `list_documents()` - Dokumente (`file`); jedes Ergebnis enthaelt bereits
  eine vorsignierte, ca. 15 Minuten gueltige S3-`public_url` zum direkten
  Download (`httpx.get(doc["public_url"])`), kein separater
  Download-Endpunkt noetig.
- `client.request(method, path, **httpx_kwargs)` fuer alles andere.

## Package-Struktur

```
estw_client/
├── exceptions.py     # EstwClientError, AuthenticationError, ApiError
├── formatting.py      # generische Absatz-/Dict-Formatierung fuers CLI
├── _jwt.py            # generische JWT-Payload-Dekodierung
├── tokens.py           # TokenSet/TokenStore
├── completion.py       # `estw completion` - argcomplete-Setup
├── auth.py             # Login (pycognito/AWS Cognito, kein Browser noetig)
├── client.py           # EstwClient - REST-Client fuers Installateurportal
└── cli.py              # `estw`-Einstiegspunkt
```

## Entwicklung

```bash
uv sync
uv run pytest --cov=estw_client --cov-report=term-missing
pre-commit run --all-files
```
