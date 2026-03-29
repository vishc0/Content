"""
generate_article.py
--------------------
Uses the GitHub Models API (openai-compatible endpoint) with the Copilot-backed
model to research a topic and write a detailed, fact-based Markdown article.

Environment variables
---------------------
GITHUB_TOKEN   – GitHub token with access to GitHub Models (automatically
                 provided inside GitHub Actions).
MODEL          – (optional) model name, defaults to openai/gpt-4o.
"""

from __future__ import annotations

import os
import sys
import textwrap
from openai import OpenAI


GITHUB_MODELS_BASE_URL = "https://models.inference.ai.azure.com"
DEFAULT_MODEL = "openai/gpt-4o"


def get_client() -> OpenAI:
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise EnvironmentError("GITHUB_TOKEN environment variable is not set.")
    return OpenAI(base_url=GITHUB_MODELS_BASE_URL, api_key=token)


def generate_article(topic: str) -> str:
    """Research *topic* and return a detailed Markdown article as a string."""
    client = get_client()
    model = os.environ.get("MODEL", DEFAULT_MODEL)

    system_prompt = textwrap.dedent("""\
        You are an expert researcher and professional content writer.
        When given a topic you:
        1. Research it thoroughly using your knowledge up to your training cut-off.
        2. Write a detailed, well-structured article in Markdown format.
        3. Include:
           - An engaging title (H1)
           - A brief introduction
           - Multiple sections with H2/H3 headings
           - Bullet points or numbered lists where appropriate
           - Key facts and statistics (clearly labelled as approximate where needed)
           - A concise conclusion
        4. Keep the tone professional yet accessible.
        5. Aim for at least 600 words.
    """)

    user_prompt = f"Write a detailed, fact-based article about the following topic:\n\n{topic}"

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.7,
        # 2000 tokens ≈ 1500 words, comfortably exceeding the 600-word minimum
        # while staying within typical model context limits.
        max_tokens=2000,
    )

    return response.choices[0].message.content


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python generate_article.py '<topic>'", file=sys.stderr)
        sys.exit(1)
    topic_arg = " ".join(sys.argv[1:])
    article = generate_article(topic_arg)
    print(article)
