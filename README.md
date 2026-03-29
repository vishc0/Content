# Content

A continuously updated content repository that automatically researches, writes, and distributes in-depth articles on topics of interest — powered by GitHub Copilot and GitHub Actions.

## How It Works

1. **Topics** are maintained in [`Topics.md`](Topics.md). Add or edit topics there to drive what gets researched and written.
2. **A scheduled pipeline** (`.github/workflows/generate-content.yml`) runs daily and:
   - Reads every topic from `Topics.md`.
   - Uses the **GitHub Models / Copilot** API to research each topic and write a detailed, fact-based article.
   - Saves every article as a Markdown file in the `articles/YYYY-MM-DD/` folder.
   - **Posts** the article to LinkedIn.
   - **Emails** the article to every subscriber listed in [`Subscribers.md`](Subscribers.md).
3. **Subscribers** are managed in [`Subscribers.md`](Subscribers.md). Add a Gmail address there to start receiving articles.

## Repository Structure

```
Content/
├── README.md            # This file
├── Topics.md            # Master list of topics to research & write about
├── Subscribers.md       # Email subscriber list
├── articles/            # Generated articles (organised by date)
│   └── YYYY-MM-DD/
│       └── <topic-slug>.md
├── scripts/
│   ├── generate_article.py   # Research & write articles via GitHub Copilot
│   ├── post_to_linkedin.py   # Publish articles to LinkedIn
│   └── send_email.py         # Send articles to subscribers by email
└── .github/
    └── workflows/
        └── generate-content.yml  # Scheduled GitHub Actions pipeline
```

## Required Secrets

Configure the following secrets in **Settings → Secrets and variables → Actions**:

| Secret | Description |
|---|---|
| `GITHUB_TOKEN` | Automatically provided by GitHub Actions (used for Copilot/Models API) |
| `LINKEDIN_ACCESS_TOKEN` | OAuth 2.0 access token for your LinkedIn account |
| `LINKEDIN_PERSON_URN` | Your LinkedIn person URN (e.g. `urn:li:person:XXXXXXXX`) |
| `EMAIL_ADDRESS` | Gmail address used to send the newsletter |
| `EMAIL_PASSWORD` | Gmail App Password for the sender account |

## Running Manually

The workflow can also be triggered on demand from the **Actions** tab → **Generate Content** → **Run workflow**.

## Topics Covered

See [`Topics.md`](Topics.md) for the full, up-to-date list. Current categories include:

- 📰 Daily Headlines & hot topics around the world
- 💼 Passive / semi-passive business ideas
- 🧠 IT Sales mindset & customer psychology
- 🚀 Future business ideas with near-zero investment
- 🏠 Real-estate market chronicles (wholesaling, BRRRR, fix & flip, …)
- 💰 Best deals & latest money-making trends in real estate

## Adding a New Topic

Edit `Topics.md` and add a line under the appropriate section:

```markdown
- Your new topic here
```

The next pipeline run will automatically research and publish an article on it.

## Subscribing / Unsubscribing

Edit `Subscribers.md` and add or remove a Gmail address. Changes take effect on the next pipeline run.
