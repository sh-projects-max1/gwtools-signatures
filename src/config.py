"""Configuration loaded from a local ``config.json`` beside the app.

Unlike the GKE deployment (env vars / Secret Manager), the portable tool reads a
small JSON file from :func:`appdir.app_dir`, keeping everything in one folder.

Authentication is keyless: there is no service-account key file. The operator
signs in with their own Google account (see ``auth.py``) and the tool impersonates
the service account named here.
"""
import json
import os

from appdir import app_dir, resource_dir


def _config_path() -> str:
    """Prefer config.json beside the exe (portable), else the baked-in copy."""
    beside = os.path.join(app_dir(), "config.json")
    return beside if os.path.exists(beside) else os.path.join(resource_dir(), "config.json")


CONFIG_PATH = _config_path()


def _load() -> dict:
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}
    except json.JSONDecodeError as e:
        raise SystemExit(f"config.json is not valid JSON ({CONFIG_PATH}): {e}")


_data = _load()


class Config:
    # The tenant's primary domain, e.g. "example.com.au".
    GOOGLE_DOMAIN = _data.get("google_domain", "")
    # A super-admin / user-management admin in the tenant. The service account
    # impersonates this account to read the directory.
    GOOGLE_ADMIN_EMAIL = _data.get("google_admin_email", "")
    # The service account that is authorized for domain-wide delegation in the
    # tenant's Admin Console. Impersonated keylessly via signJwt.
    SERVICE_ACCOUNT_EMAIL = _data.get("service_account_email", "")
    # OAuth client (Desktop type) used for the operator sign-in. Absolute paths
    # are used as-is; relative paths prefer beside-the-exe, else the baked-in copy.
    _oauth = _data.get("oauth_client_file", "oauth_client.json")
    if os.path.isabs(_oauth):
        OAUTH_CLIENT_FILE = _oauth
    else:
        _beside = os.path.join(app_dir(), _oauth)
        OAUTH_CLIENT_FILE = _beside if os.path.exists(_beside) else os.path.join(resource_dir(), _oauth)
    # Optional OU filter for "apply to all". Blank = every non-suspended user.
    STAFF_OU_PATH = _data.get("staff_ou_path", "")
    # Only used to sign Flask flash-message cookies on localhost.
    SECRET_KEY = _data.get("secret_key", "portable-signature-tool-local")

    @classmethod
    def validate(cls):
        """Raise SystemExit with a friendly message if required values are missing."""
        problems = []
        if not cls.GOOGLE_DOMAIN:
            problems.append('"google_domain" is missing')
        if not cls.GOOGLE_ADMIN_EMAIL:
            problems.append('"google_admin_email" is missing')
        if not cls.SERVICE_ACCOUNT_EMAIL:
            problems.append('"service_account_email" is missing')
        if not os.path.exists(cls.OAUTH_CLIENT_FILE):
            problems.append(f"OAuth client file not found at {cls.OAUTH_CLIENT_FILE}")
        if problems:
            joined = "\n  - ".join(problems)
            raise SystemExit(
                f"Configuration is incomplete (edit {CONFIG_PATH}):\n  - {joined}"
            )
