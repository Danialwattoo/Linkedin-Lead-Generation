# Candidate Profile Ingestion

Small Python Apify ingestion starter for collecting profile-like records from sources you are authorized to access.

This project is intentionally source-agnostic. Do not use it to scrape LinkedIn or other sites in ways that violate their terms or collect personal data without a valid basis.

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Edit `.env`:

```env
APIFY_TOKEN=your_apify_api_token_here
APIFY_ACTOR_ID=your_approved_actor_id_here
APIFY_MAX_ITEMS=20
APIFY_START_PAGE=1
```

## Run

```bash
python src\fetch_profiles.py
```

The script writes normalized output to:

```text
data/profiles.json
```

Then convert raw profile fields into simple strings for semantic search:

```bash
python src\normalize_profiles.py
```

The normalized output is written to:

```text
data/profiles.normalized.json
```

## Output Shape

Each profile is normalized to:

```json
{
  "id": "profile id or url",
  "name": "Candidate Name",
  "title": "Current title/headline",
  "location": "Location",
  "summary": "Profile summary",
  "skills": [],
  "experience": [],
  "education": [],
  "profileUrl": "https://example.com/profile",
  "raw": {}
}
```

Later, your backend can read `data/profiles.json`, create embeddings from `summary`, `title`, `skills`, and `experience`, then run semantic search against the HR job description.
For semantic search, prefer `data/profiles.normalized.json` and use the `embeddingText` field.
