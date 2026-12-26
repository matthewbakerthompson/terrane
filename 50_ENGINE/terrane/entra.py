"""Who is calling, from a Microsoft Entra ID token: the sign-in of
`terrane mcp` when it answers beyond its own machine.

An assistant sends the token its person signed in with, and it is checked
here and not left to a proxy, so the address is safe on any platform,
whatever stands in front of it: the signature against the tenant's published
keys, that the tenant issued it, that it was issued for this server, that it
has not expired, and that it is a person's and carries the scope. PyJWT comes
with the MCP SDK, so this module, like `terrane.mcp_server`, needs the `mcp`
extra.
"""

from __future__ import annotations

import re
import sys
import threading
import time
from typing import Any, Callable, Dict, List, Optional, Sequence

TENANT = re.compile(r"^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$")

#: Seconds the tenant's keys are kept. Entra rolls them, and one taken back
#: is not to be honored for good.
KEYS_KEPT = 24 * 3600
#: Seconds between two fetches made for a key nobody has heard of, so a
#: caller sending made-up tokens cannot have this server ask Entra for each.
ASK_AGAIN = 30


def published_keys(tenant: str) -> Dict[str, Any]:
    """The tenant's signing keys, by id."""
    import jwt

    client = jwt.PyJWKClient("https://login.microsoftonline.com/%s/discovery/v2.0/keys" % tenant, timeout=10)
    return {key.key_id: key.key for key in client.get_signing_keys(refresh=True)}


class EntraTokens:
    """The SDK's `TokenVerifier`, for one tenant and one server."""

    def __init__(self, tenant: str, audiences: Sequence[str], scope: str,
                 keys: Callable[[str], Dict[str, Any]] = published_keys) -> None:
        if not TENANT.match(str(tenant).lower()):
            # A domain's name finds the same tenant and never equals the id a
            # token carries; `common` would let in every tenant there is.
            raise ValueError("--tenant is the tenant's id, as 00000000-0000-0000-0000-000000000000, not %r" % tenant)
        self.tenant, self.scope = str(tenant).lower(), scope
        self.audiences = [a for a in audiences if a]
        if not self.audiences or not scope:
            raise ValueError("a sign-in needs an --audience and a --scope a token has to carry")
        self._fetch, self._keys, self._asked = keys, {}, 0.0  # type: Any, Dict[str, Any], float
        self._lock = threading.Lock()

    @property
    def issuers(self) -> List[str]:
        # Which of the two a token has is the registration's setting.
        return ["https://login.microsoftonline.com/%s/v2.0" % self.tenant, "https://sts.windows.net/%s/" % self.tenant]

    def _key(self, kid: str) -> Any:
        with self._lock:
            age = time.monotonic() - self._asked
            if not self._asked or age > KEYS_KEPT or kid not in self._keys and age > ASK_AGAIN:
                self._asked = time.monotonic()
                try:
                    self._keys = self._fetch(self.tenant)
                except Exception as exc:  # noqa: BLE001 - whatever failed, nobody is let in by it
                    print("terrane mcp: the tenant's keys could not be read: %s" % exc, file=sys.stderr)
            return self._keys.get(kid)

    def read(self, token: str) -> Optional[Dict[str, Any]]:
        """The token's claims, or None for one that does not let anyone in."""
        import jwt

        try:
            header = jwt.get_unverified_header(token)
            key = self._key(str(header.get("kid") or ""))
            if key is None:
                return None
            claims = jwt.decode(token, key, algorithms=["RS256"], audience=self.audiences, issuer=self.issuers,
                                leeway=60, options={"require": ["exp", "iss", "aud"]})
        except (jwt.PyJWTError, ValueError, TypeError):
            return None
        # `scp` is what a person agreed to; a token of an application's own
        # has none, and there would be nobody to name on a proposal.
        if str(claims.get("tid") or "").lower() != self.tenant or self.scope not in str(claims.get("scp") or "").split():
            return None
        return claims

    async def verify_token(self, token: str) -> Any:
        import anyio
        from mcp.server.auth.provider import AccessToken

        claims = await anyio.to_thread.run_sync(self.read, token)
        if claims is None:
            return None
        return AccessToken(token=token, client_id=str(claims.get("azp") or claims.get("appid") or "unknown"),
                           scopes=str(claims["scp"]).split(), expires_at=int(claims["exp"]),
                           subject=str(claims.get("oid") or claims.get("sub") or "") or None, claims=claims)


def person(claims: Optional[Dict[str, Any]]) -> str:
    """Who a token says is asking, as a reviewer would know them."""
    claims = claims or {}
    name = " ".join(str(claims.get("name") or "").split())
    login = next((str(claims[k]).strip() for k in ("preferred_username", "upn", "unique_name") if claims.get(k)), "")
    return "%s (%s)" % (name, login) if name and login and name != login else name or login
