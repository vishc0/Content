"""
post_to_linkedin.py
--------------------
Publishes a text/Markdown article to LinkedIn as a text post using the
LinkedIn Marketing API v2.

Environment variables
---------------------
LINKEDIN_ACCESS_TOKEN  – OAuth 2.0 Bearer token with w_member_social scope.
LINKEDIN_PERSON_URN    – e.g. "urn:li:person:XXXXXXXX"
"""

from __future__ import annotations

import os
import sys
import requests


LINKEDIN_API_URL = "https://api.linkedin.com/v2/ugcPosts"


def post_to_linkedin(title: str, body: str) -> dict:
    """Post *body* (Markdown article) to LinkedIn.  Returns the API response."""
    token = os.environ.get("LINKEDIN_ACCESS_TOKEN")
    person_urn = os.environ.get("LINKEDIN_PERSON_URN")

    if not token:
        raise EnvironmentError("LINKEDIN_ACCESS_TOKEN environment variable is not set.")
    if not person_urn:
        raise EnvironmentError("LINKEDIN_PERSON_URN environment variable is not set.")

    # LinkedIn text posts have a hard 3000-character limit.
    # We cap at 2900 to leave room for the truncation notice appended below.
    max_len = 2900
    text = f"{title}\n\n{body}"
    if len(text) > max_len:
        text = text[:max_len] + "\n\n… (read the full article in the repository)"

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
        "X-Restli-Protocol-Version": "2.0.0",
    }

    payload = {
        "author": person_urn,
        "lifecycleState": "PUBLISHED",
        "specificContent": {
            "com.linkedin.ugc.ShareContent": {
                "shareCommentary": {
                    "text": text,
                },
                "shareMediaCategory": "NONE",
            }
        },
        "visibility": {
            "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC",
        },
    }

    response = requests.post(LINKEDIN_API_URL, json=payload, headers=headers, timeout=30)
    response.raise_for_status()
    return response.json()


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python post_to_linkedin.py '<title>' '<body>'", file=sys.stderr)
        sys.exit(1)
    _title = sys.argv[1]
    _body = sys.argv[2]
    result = post_to_linkedin(_title, _body)
    print("LinkedIn post created:", result)
