"""estw-client: inoffizieller Python-Client fuer das ESTW Installateursportal.

    from estw_client import EstwClient, TokenStore
    from estw_client.auth import login

ESTW hat (anders als z.B. Bayernwerk) nur ein einziges, einheitliches
Installateursportal (epilot Customer Portal), daher kein Aufsplitten in
mehrere Untermodule wie bei bayernwerk-client.
"""

from estw_client.exceptions import ApiError, AuthenticationError, EstwClientError

__all__ = [
    "ApiError",
    "AuthenticationError",
    "EstwClientError",
]
