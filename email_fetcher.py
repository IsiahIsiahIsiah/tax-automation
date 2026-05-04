"""Fetch payslip PDF attachments from Outlook using Microsoft Graph API."""

import json
import os
from pathlib import Path

import msal
import requests

GRAPH_BASE = "https://graph.microsoft.com/v1.0"
SCOPES = ["Mail.Read"]
TOKEN_CACHE_PATH = Path(__file__).parent / "token_cache.json"
PAYSLIPS_DIR = Path(__file__).parent / "payslips"


def _build_app(client_id: str) -> msal.PublicClientApplication:
    """Build MSAL app with persistent token cache."""
    cache = msal.SerializableTokenCache()
    if TOKEN_CACHE_PATH.exists():
        cache.deserialize(TOKEN_CACHE_PATH.read_text())

    app = msal.PublicClientApplication(
        client_id,
        authority="https://login.microsoftonline.com/consumers",
        token_cache=cache,
    )
    return app, cache


def _get_token(client_id: str) -> str:
    """Authenticate and return an access token. Uses cached token if available."""
    app, cache = _build_app(client_id)

    accounts = app.get_accounts()
    if accounts:
        result = app.acquire_token_silent(SCOPES, account=accounts[0])
        if result and "access_token" in result:
            return result["access_token"]

    # Device code flow — user opens a URL and enters a code
    flow = app.initiate_device_flow(scopes=SCOPES)
    if "user_code" not in flow:
        raise RuntimeError(f"Failed to start device flow: {flow}")

    print(f"\n  To sign in, open: {flow['verification_uri']}")
    print(f"  Enter code: {flow['user_code']}\n")

    result = app.acquire_token_by_device_flow(flow)

    if "access_token" not in result:
        raise RuntimeError(f"Authentication failed: {result.get('error_description', result)}")

    # Persist cache
    if cache.has_state_changed:
        TOKEN_CACHE_PATH.write_text(cache.serialize())

    return result["access_token"]


def fetch_payslip_emails(client_id: str, sender: str, fy_start: str = "2025-07-01", fy_end: str = "2026-06-30"):
    """
    Search Outlook for emails from the payslip sender within the FY date range
    that have attachments. Returns list of message metadata.
    """
    token = _get_token(client_id)
    headers = {"Authorization": f"Bearer {token}"}

    # OData filter for sender + date range + has attachments
    filter_query = (
        f"from/emailAddress/address eq '{sender}' "
        f"and receivedDateTime ge {fy_start}T00:00:00Z "
        f"and receivedDateTime le {fy_end}T23:59:59Z "
        f"and hasAttachments eq true"
    )

    url = f"{GRAPH_BASE}/me/messages"
    params = {
        "$filter": filter_query,
        "$select": "id,subject,receivedDateTime,from",
        "$orderby": "receivedDateTime asc",
        "$top": 100,
    }

    resp = requests.get(url, headers=headers, params=params)
    resp.raise_for_status()
    messages = resp.json().get("value", [])
    print(f"Found {len(messages)} payslip emails.")
    return messages


def download_attachments(client_id: str, messages: list) -> list[Path]:
    """Download PDF attachments from the given messages. Returns list of saved file paths."""
    token = _get_token(client_id)
    headers = {"Authorization": f"Bearer {token}"}
    PAYSLIPS_DIR.mkdir(exist_ok=True)

    downloaded = []

    for msg in messages:
        msg_id = msg["id"]
        date_str = msg["receivedDateTime"][:10]

        url = f"{GRAPH_BASE}/me/messages/{msg_id}/attachments"
        resp = requests.get(url, headers=headers)
        resp.raise_for_status()

        for att in resp.json().get("value", []):
            name = att.get("name", "")
            if not name.lower().endswith(".pdf"):
                continue

            safe_name = f"{date_str}_{name}"
            file_path = PAYSLIPS_DIR / safe_name

            if file_path.exists():
                print(f"  Skipping (already exists): {safe_name}")
                downloaded.append(file_path)
                continue

            import base64
            content = base64.b64decode(att["contentBytes"])
            file_path.write_bytes(content)
            print(f"  Downloaded: {safe_name}")
            downloaded.append(file_path)

    return downloaded
