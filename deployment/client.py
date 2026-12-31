"""Private Windows OAuth cache for CareOps. Never prompt in unattended runs."""

import json
import logging
import os
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlparse

import win32crypt
from databricks.sdk import WorkspaceClient, oauth
from databricks.sdk.core import Config

HOME = Path(os.environ["LOCALAPPDATA"]) / "CareOps360"
logging.getLogger("databricks").setLevel(logging.CRITICAL)


def store(name, data):
    HOME.mkdir(parents=True, exist_ok=True)
    tmp = HOME / (name + ".tmp")
    tmp.write_bytes(
        win32crypt.CryptProtectData(json.dumps(data).encode(), "CareOps360", None, None, None, 1)
    )
    tmp.replace(HOME / name)


def load(name):
    return json.loads(
        win32crypt.CryptUnprotectData((HOME / name).read_bytes(), None, None, None, 1)[1]
    )


class Cache(oauth.TokenCache):
    def save(self, credentials):
        store("oauth.bin", credentials.as_dict())

    def load(self):
        if not (HOME / "oauth.bin").exists():
            return None
        return oauth.SessionCredentials.from_dict(
            load("oauth.bin"),
            token_endpoint=self._oidc_endpoints.token_endpoint,
            client_id=self._client_id,
            client_secret=self._client_secret,
            redirect_url=self._redirect_url,
        )


def client(host=None):
    interactive = bool(host)
    if interactive:
        u = urlparse(host)
        if (
            u.scheme != "https"
            or not u.hostname
            or not u.hostname.endswith(".cloud.databricks.com")
            or u.netloc != u.hostname
            or u.path
        ):
            raise ValueError("expected workspace origin")
        if (HOME / "host.bin").exists() and load("host.bin") != host:
            raise ValueError("workspace mismatch")
        store("host.bin", host)
    else:
        host = load("host.bin")
        if not (HOME / "oauth.bin").exists():
            raise RuntimeError("sign in first")
    with patch.object(oauth, "TokenCache", Cache):
        if interactive:
            w = WorkspaceClient(config=Config(host=host, auth_type="external-browser"))
        else:
            with patch.object(
                oauth.OAuthClient,
                "initiate_consent",
                side_effect=RuntimeError("renew login interactively"),
            ):
                w = WorkspaceClient(config=Config(host=host, auth_type="external-browser"))
        w.current_user.me()
        return w


if __name__ == "__main__":
    import sys

    w = client(sys.argv[1] if len(sys.argv) > 1 else None)
    print(
        "Authenticated. CareOps jobs",
        sum(j.settings.name.startswith("CareOps360 H01 ") for j in w.jobs.list()),
    )
    print(
        "Serverless warehouses", sum(bool(x.enable_serverless_compute) for x in w.warehouses.list())
    )
