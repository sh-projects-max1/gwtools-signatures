"""Keyless authentication.

Instead of a downloaded service-account key (blocked by the
``iam.managed.disableServiceAccountKeyCreation`` org policy), the operator signs
in once with their Google account. That sign-in is used to impersonate the
service account via the IAM Credentials ``signJwt`` API, and the signed JWT is
exchanged for a short-lived access token that acts as a Workspace user through
the service account's domain-wide delegation — all without a private key on disk.

Requirements (one-time, see README):
  * An OAuth client (Desktop type) — its JSON sits beside the exe as
    ``oauth_client.json``.
  * The signing-in account must hold ``roles/iam.serviceAccountTokenCreator`` on
    the service account so it may sign JWTs as it.
  * The service account must be authorized for domain-wide delegation in the
    tenant's Admin Console (the gmail + directory scopes).
"""
import json
import os
import time

import requests
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from appdir import data_dir
from config import Config

# Scope the *operator's* sign-in needs to call the IAM Credentials API.
_CLOUD_SCOPE = ["https://www.googleapis.com/auth/cloud-platform"]
_TOKEN_PATH = os.path.join(data_dir(), "token.json")
_TOKEN_URI = "https://oauth2.googleapis.com/token"

_source: Credentials | None = None


def _load_cached() -> Credentials | None:
    if not os.path.exists(_TOKEN_PATH):
        return None
    try:
        return Credentials.from_authorized_user_file(_TOKEN_PATH, _CLOUD_SCOPE)
    except (ValueError, json.JSONDecodeError):
        return None


def _save(creds: Credentials):
    with open(_TOKEN_PATH, "w", encoding="utf-8") as f:
        f.write(creds.to_json())


def ensure_login() -> Credentials:
    """Return valid operator credentials, running the browser sign-in if needed.

    Call this once at startup (it may open a browser). After the first run the
    cached refresh token is reused silently.
    """
    global _source
    creds = _load_cached()
    if creds and creds.valid:
        _source = creds
        return creds
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        _save(creds)
        _source = creds
        return creds
    # First time on this machine: interactive consent via a loopback redirect.
    flow = InstalledAppFlow.from_client_secrets_file(Config.OAUTH_CLIENT_FILE, _CLOUD_SCOPE)
    creds = flow.run_local_server(port=0, prompt="consent")
    _save(creds)
    _source = creds
    return creds


def _source_creds() -> Credentials:
    global _source
    if _source is None:
        _source = _load_cached()
    if _source is None:
        raise RuntimeError("Not signed in — restart the tool to sign in.")
    if _source.expired and _source.refresh_token:
        _source.refresh(Request())
        _save(_source)
    return _source


def delegated_credentials(subject: str, scopes: list[str]) -> Credentials:
    """Mint an access token that acts as ``subject`` for ``scopes`` via the
    service account's domain-wide delegation, using signJwt (no key file)."""
    iam = build("iamcredentials", "v1", credentials=_source_creds(), cache_discovery=False)
    now = int(time.time())
    payload = {
        "iss": Config.SERVICE_ACCOUNT_EMAIL,
        "sub": subject,
        "scope": " ".join(scopes),
        "aud": _TOKEN_URI,
        "iat": now,
        "exp": now + 3600,
    }
    name = f"projects/-/serviceAccounts/{Config.SERVICE_ACCOUNT_EMAIL}"
    signed = iam.projects().serviceAccounts().signJwt(
        name=name, body={"payload": json.dumps(payload)}
    ).execute()["signedJwt"]

    resp = requests.post(
        _TOKEN_URI,
        data={
            "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
            "assertion": signed,
        },
        timeout=30,
    )
    resp.raise_for_status()
    access_token = resp.json()["access_token"]
    return Credentials(token=access_token, scopes=scopes)
