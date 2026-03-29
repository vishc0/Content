"""
main.py
--------
Orchestration script for the content pipeline.

Steps for every topic in Topics.md:
  1. Generate a detailed article using the GitHub Models / Copilot API.
  2. Save the article to articles/<date>/<slug>.md.
  3. Post the article to LinkedIn.
  4. Email the article to all subscribers in Subscribers.md.

Usage
-----
    python scripts/main.py

The script expects the following environment variables to be set:
    GITHUB_TOKEN            – for GitHub Models API
    LINKEDIN_ACCESS_TOKEN   – LinkedIn OAuth token
    LINKEDIN_PERSON_URN     – LinkedIn person URN
    EMAIL_ADDRESS           – Gmail sender address
    EMAIL_PASSWORD          – Gmail App Password
"""

from __future__ import annotations

import os
import re
import sys
from datetime import date
from pathlib import Path

import requests

# Allow imports from the scripts directory itself
sys.path.insert(0, str(Path(__file__).parent))

from generate_article import generate_article
from post_to_linkedin import post_to_linkedin
from send_email import send_email

REPO_ROOT = Path(__file__).parent.parent


def fetch_person_urn(access_token: str) -> str:
    """Fetch the LinkedIn Person URN using the /v2/userinfo endpoint.

    Returns the URN in ``urn:li:person:<sub>`` format.
    Raises ``RuntimeError`` if the request fails.
    """
    resp = requests.get(
        "https://api.linkedin.com/v2/userinfo",
        headers={"Authorization": f"Bearer {access_token}"},
        timeout=10,
    )
    if not resp.ok:
        raise RuntimeError(
            f"LinkedIn userinfo request failed: {resp.status_code} {resp.text}"
        )
    sub = resp.json().get("sub")
    if not sub:
        raise RuntimeError(f"No 'sub' field in LinkedIn userinfo response: {resp.json()}")
    return f"urn:li:person:{sub}"


def load_topics(topics_file: Path) -> list[str]:
    """Return every bullet-point topic from *topics_file*."""
    topics: list[str] = []
    for line in topics_file.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped.startswith("- "):
            topics.append(stripped[2:].strip())
    return topics


def load_subscribers(subscribers_file: Path) -> list[str]:
    """Return every email address from *subscribers_file*."""
    emails: list[str] = []
    for line in subscribers_file.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped.startswith("- "):
            candidate = stripped[2:].strip()
            if "@" in candidate:
                emails.append(candidate)
    return emails


# Maximum slug length — keeps filenames well within the 255-byte filesystem limit.
SLUG_MAX_LEN = 80


def slugify(text: str) -> str:
    """Convert *text* to a filesystem-safe slug."""
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")[:SLUG_MAX_LEN]


def save_article(topic: str, content: str, date_str: str) -> Path:
    """Write *content* to articles/<date_str>/<slug>.md and return the path."""
    out_dir = REPO_ROOT / "articles" / date_str
    out_dir.mkdir(parents=True, exist_ok=True)
    slug = slugify(topic)
    out_file = out_dir / f"{slug}.md"
    out_file.write_text(content, encoding="utf-8")
    return out_file


def extract_title(article: str) -> str:
    """Extract the first H1 heading from *article*, or return a fallback."""
    for line in article.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return "New Article"


def main() -> None:
    topics_file = REPO_ROOT / "Topics.md"
    subscribers_file = REPO_ROOT / "Subscribers.md"

    if not topics_file.exists():
        print(f"ERROR: {topics_file} not found.", file=sys.stderr)
        sys.exit(1)

    # Resolve Person URN — fetch from LinkedIn if not already set
    person_urn = os.environ.get("LINKEDIN_PERSON_URN", "").strip()
    if not person_urn:
        access_token = os.environ.get("LINKEDIN_ACCESS_TOKEN", "").strip()
        if not access_token:
            print(
                "ERROR: LINKEDIN_ACCESS_TOKEN is not set. Cannot fetch Person URN.",
                file=sys.stderr,
            )
            sys.exit(1)
        print("LINKEDIN_PERSON_URN not set — fetching from LinkedIn …")
        try:
            person_urn = fetch_person_urn(access_token)
            print(f"✅ Person URN: {person_urn}")
            print("   Add this to your environment to skip this step in future runs:")
            print(f"   LINKEDIN_PERSON_URN={person_urn}\n")
            os.environ["LINKEDIN_PERSON_URN"] = person_urn
        except RuntimeError as exc:
            print(f"ERROR: Could not fetch Person URN: {exc}", file=sys.stderr)
            sys.exit(1)

    topics = load_topics(topics_file)
    subscribers = load_subscribers(subscribers_file) if subscribers_file.exists() else []
    today = date.today().isoformat()

    print(f"Date      : {today}")
    print(f"Topics    : {len(topics)}")
    print(f"Subscribers: {len(subscribers)}")
    print()

    for i, topic in enumerate(topics, 1):
        print(f"[{i}/{len(topics)}] Processing: {topic}")

        # 1. Generate article
        print("  → Generating article …")
        try:
            article = generate_article(topic)
        except Exception as exc:
            print(f"  ✗ Article generation failed: {exc}", file=sys.stderr)
            continue

        # 2. Save to file
        article_path = save_article(topic, article, today)
        print(f"  ✓ Saved to {article_path.relative_to(REPO_ROOT)}")

        title = extract_title(article)

        # 3. Post to LinkedIn
        print("  → Posting to LinkedIn …")
        try:
            post_to_linkedin(title, article)
            print("  ✓ Posted to LinkedIn")
        except Exception as exc:
            print(f"  ✗ LinkedIn post failed: {exc}", file=sys.stderr)

        # 4. Send emails
        if subscribers:
            print(f"  → Sending email to {len(subscribers)} subscriber(s) …")
            try:
                send_email(f"[Content] {title}", article, subscribers)
            except Exception as exc:
                print(f"  ✗ Email send failed: {exc}", file=sys.stderr)
        else:
            print("  ⚠ No subscribers found — skipping email.")

        print()

    print("Pipeline complete.")


if __name__ == "__main__":
    main()
