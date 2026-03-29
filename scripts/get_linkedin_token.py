"""
get_linkedin_token.py
---------------------
One-time script to obtain a LinkedIn OAuth 2.0 access token and Person URN.

Usage
-----
    Set your app credentials as environment variables, then run:

        $env:LINKEDIN_CLIENT_ID="<your_client_id>"
        $env:LINKEDIN_CLIENT_SECRET="<your_client_secret>"
        python scripts/get_linkedin_token.py

    The script will:
      1. Open your browser to the LinkedIn OAuth consent page.
      2. Start a temporary local server to receive the callback.
      3. Exchange the auth code for an access token.
      4. Fetch your Person URN via /v2/userinfo.
      5. Print both values so you can add them to your environment.
"""

from __future__ import annotations

import os
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

import requests

# ── Configuration ────────────────────────────────────────────────────────────

CLIENT_ID = os.environ.get("LINKEDIN_CLIENT_ID", "").strip()
CLIENT_SECRET = os.environ.get("LINKEDIN_CLIENT_SECRET", "").strip()
REDIRECT_URI = "http://localhost:8000/callback"
# openid + profile gives us the 'sub' field (Person URN)
# w_member_social lets the main pipeline post on your behalf
SCOPE = "openid profile email w_member_social"

# ── OAuth handler ─────────────────────────────────────────────────────────────

_result: dict = {}


class _CallbackHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802
        params = parse_qs(urlparse(self.path).query)
        code = params.get("code", [None])[0]
        error = params.get("error", [None])[0]

        if error:
            _result["error"] = params.get("error_description", [error])[0]
            body = b"<h2>Authentication failed. You can close this tab.</h2>"
        elif code:
            _result["code"] = code
            body = b"<h2>Authentication successful! You can close this tab.</h2>"
        else:
            _result["error"] = "No code or error received."
            body = b"<h2>Unexpected response. You can close this tab.</h2>"

        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_):  # silence default request logging
        pass


# ── Helpers ───────────────────────────────────────────────────────────────────

def exchange_code(code: str) -> dict:
    resp = requests.post(
        "https://www.linkedin.com/oauth/v2/accessToken",
        data={
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": REDIRECT_URI,
            "client_id": CLIENT_ID,
            "client_secret": CLIENT_SECRET,
        },
        timeout=15,
    )
    resp.raise_for_status()
    return resp.json()


def fetch_person_urn(access_token: str) -> str:
    resp = requests.get(
        "https://api.linkedin.com/v2/userinfo",
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=10,
    )
    resp.raise_for_status()
    sub = resp.json().get("sub")
    if not sub:
        raise RuntimeError(f"No 'sub' in userinfo response: {resp.json()}")
    return f"urn:li:person:{sub}"


# ── Main ──────────────────────────────────────────────────────────────────────

def main() -> None:
    if not CLIENT_ID or not CLIENT_SECRET:
        print(
            "ERROR: LINKEDIN_CLIENT_ID and LINKEDIN_CLIENT_SECRET must be set.",
            file=sys.stderr,
        )
        print(
            "\nExample (PowerShell):\n"
            '  $env:LINKEDIN_CLIENT_ID="<id>"\n'
            '  $env:LINKEDIN_CLIENT_SECRET="<secret>"\n'
            "  python scripts/get_linkedin_token.py",
            file=sys.stderr,
        )
        sys.exit(1)

    auth_url = (
        "https://www.linkedin.com/oauth/v2/authorization"
        f"?response_type=code"
        f"&client_id={CLIENT_ID}"
        f"&redirect_uri={REDIRECT_URI}"
        f"&scope={SCOPE.replace(' ', '%20')}"
    )

    print("Opening browser for LinkedIn login …")
    print(f"If it doesn't open automatically, visit:\n  {auth_url}\n")
    webbrowser.open(auth_url)

    print("Waiting for OAuth callback on http://localhost:8000 …")
    server = HTTPServer(("localhost", 8000), _CallbackHandler)
    server.handle_request()  # handles exactly one request then returns

    if "error" in _result:
        print(f"\nERROR: {_result['error']}", file=sys.stderr)
        sys.exit(1)

    code = _result["code"]
    print("Authorization code received. Exchanging for access token …")

    try:
        token_data = exchange_code(code)
    except requests.HTTPError as exc:
        print(f"ERROR: Token exchange failed: {exc}", file=sys.stderr)
        sys.exit(1)

    access_token = token_data.get("access_token")
    if not access_token:
        print(f"ERROR: No access_token in response: {token_data}", file=sys.stderr)
        sys.exit(1)

    print("Fetching Person URN …")
    try:
        person_urn = fetch_person_urn(access_token)
    except (requests.HTTPError, RuntimeError) as exc:
        print(f"ERROR: Could not fetch Person URN: {exc}", file=sys.stderr)
        sys.exit(1)

    print("\n" + "=" * 60)
    print("✅  SUCCESS — add these to your environment:")
    print("=" * 60)
    print(f"LINKEDIN_ACCESS_TOKEN={access_token}")
    print(f"LINKEDIN_PERSON_URN={person_urn}")
    if "refresh_token" in token_data:
        print(f"LINKEDIN_REFRESH_TOKEN={token_data['refresh_token']}")
    print("=" * 60)
    print(f"\nToken expires in: {token_data.get('expires_in', 'unknown')} seconds")


if __name__ == "__main__":
    main()
