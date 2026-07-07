# LinkedIn Lead Generation Pipeline

An automated, end-to-end candidate ingestion system that scrapes LinkedIn profiles via Apify, normalizes the raw data, stores it in MongoDB, and exposes a REST API for querying and searching candidates.

---

## Table of Contents

- [Overview](#overview)
- [Pipeline in Action](#pipeline-in-action)
- [Architecture](#architecture)
- [Project Structure](#project-structure)
- [File Reference](#file-reference)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [API Reference](#api-reference)
- [Data Flow](#data-flow)
- [License](#license)

---

## Overview

This pipeline automates the process of building a candidate database from LinkedIn. It runs three sequential stages:

| Stage | Script | Description |
|-------|--------|-------------|
| 1. Fetch | `src/fetch_profiles.py` | Calls the Apify LinkedIn actor and saves raw JSON to disk |
| 2. Normalize | `src/normalize_profiles.py` | Cleans, structures, and builds `embeddingText` for each profile |
| 3. Store | `src/save_to_mongodb.py` | Upserts all normalized profiles into MongoDB |

The `run_pipeline.py` runner executes all three stages in order. The `src/app.py` FastAPI server provides REST endpoints to list, retrieve, search, and re-trigger the pipeline.

---

## Pipeline in Action

The screenshot below shows real terminal output of the pipeline running all three stages successfully — fetching 20 LinkedIn profiles for the search query `AI Engineer Lahore`, normalizing them, and upserting into MongoDB with 61 total records in the collection.

![Pipeline terminal output showing all 3 stages completing successfully](1.png)

The pipeline runs sequentially: Fetch Profiles → Normalize Profiles → Save to MongoDB. If any stage fails, execution halts immediately with a non-zero exit code.

---

## Architecture

```
+---------------------------------------------------------------------+
|                   LinkedIn Lead Generation Pipeline                 |
|                                                                     |
|  +-------------+    +------------------+    +-------------------+  |
|  |   Apify     |───>|  fetch_profiles  |───>|  data/profiles    |  |
|  |  LinkedIn   |    |     .py          |    |    .json (raw)    |  |
|  |   Actor     |    +------------------+    +---------+---------+  |
|  +-------------+                                      |            |
|                                                       v            |
|                                          +----------------------+  |
|                                          |  normalize_profiles  |  |
|                                          |        .py           |  |
|                                          +----------+-----------+  |
|                                                     |              |
|                                                     v              |
|                                   +------------------------------+ |
|                                   |  data/profiles.normalized    | |
|                                   |        .json                 | |
|                                   +--------------+---------------+ |
|                                                  |                 |
|                                                  v                 |
|                          +---------------------------------------+ |
|                          |         save_to_mongodb.py            | |
|                          |     Upsert by 'id' field              | |
|                          +------------------+--------------------+ |
|                                             |                      |
|                                             v                      |
|                              +--------------------------+          |
|                              |         MongoDB          |          |
|                              |  linkedin_leads DB       |<------+  |
|                              |  normalized_profiles     |       |  |
|                              +--------------------------+       |  |
|                                                                 |  |
|              +--------------------------------------------------+  |
|              |            FastAPI  (src/app.py)                     |
|              |  GET  /candidates        - list all profiles         |
|              |  GET  /candidates/{id}   - get single profile        |
|              |  POST /candidates/search - keyword search            |
|              |  POST /pipeline/trigger  - re-run in background      |
+----------------------------------------------------------------------+
```

---

## Project Structure

```
Linkedin-Lead-Generation/
|
|-- run_pipeline.py           # Master pipeline runner (executes all 3 stages)
|-- requirements.txt          # Python package dependencies
|-- .env                      # Local secrets — never committed to git
|-- .env.example              # Template — copy to .env to get started
|-- 1.png                     # Pipeline terminal screenshot
|
|-- src/
|   |-- app.py                # FastAPI REST API server
|   |-- fetch_profiles.py     # Stage 1: scrape LinkedIn via Apify
|   |-- normalize_profiles.py # Stage 2: clean and structure raw data
|   |-- save_to_mongodb.py    # Stage 3: upsert profiles to MongoDB
|   `-- utils.py              # Shared text-cleaning utility functions
|
`-- data/                     # Auto-created at runtime, git-ignored
    |-- profiles.json          # Raw output from Stage 1
    `-- profiles.normalized.json # Cleaned output from Stage 2
```

---

## File Reference

### run_pipeline.py

The master orchestrator. Runs all three stages sequentially using `subprocess`. If any stage fails, the pipeline halts immediately and exits with a non-zero code, preventing partial or corrupt data from reaching MongoDB.

```bash
python run_pipeline.py
```

---

### src/fetch_profiles.py

**Stage 1 — Data Fetching**

Reads `APIFY_TOKEN`, `APIFY_ACTOR_ID`, and search parameters from `.env`, calls the Apify actor (`harvestapi/linkedin-profile-search`), waits for the run to complete, and saves the raw profile items to `data/profiles.json`.

Configuration variables:

| Variable | Description | Default |
|----------|-------------|---------|
| `APIFY_SEARCH_QUERY` | LinkedIn search keyword | `Python developer` |
| `APIFY_MAX_ITEMS` | Maximum profiles to fetch | `20` |
| `APIFY_TAKE_PAGES` | Number of result pages | `1` |
| `APIFY_START_PAGE` | Starting page number | `1` |

---

### src/normalize_profiles.py

**Stage 2 — Data Normalization**

Reads `data/profiles.json`, cleans all text fields using `src/utils.py`, normalizes the nested `skills`, `experience`, and `education` arrays, and builds a plain-text `embeddingText` field for each profile. This field concatenates all key profile information into a single string, ready for future vector embedding. Output is saved to `data/profiles.normalized.json`.

Example `embeddingText` format:

```
Name: John Doe
Title: Senior Python Developer
Location: New York, USA
Summary: 8 years of experience in backend systems...
Skills: Python, FastAPI, MongoDB, Docker
Experience: Backend Engineer at Acme Corp for 3 years; ...
Education: BSc Computer Science MIT
```

---

### src/save_to_mongodb.py

**Stage 3 — Database Storage**

Reads `data/profiles.normalized.json`, connects to MongoDB using `MONGO_URI`, and upserts each profile using the `id` field as the unique key. Running this stage multiple times is safe — no duplicate records are created. Prints a final summary of records processed and total collection size.

---

### src/app.py

**FastAPI REST Server**

Provides four REST endpoints to interact with stored candidates. Supports CORS for frontend integration. Start the server with:

```bash
uvicorn src.app:app --reload
```

Interactive API documentation is available at `http://127.0.0.1:8000/docs`.

---

### src/utils.py

**Shared Utility Functions**

Two helper functions used across all pipeline stages:

- `clean_text(value)` — strips leading/trailing whitespace, returns `None` if the result is empty
- `as_list(value)` — safely coerces any value into a Python list

---

### requirements.txt

| Package | Purpose |
|---------|---------|
| `apify-client` | Trigger Apify actors and fetch result datasets |
| `python-dotenv` | Load environment variables from `.env` |
| `pymongo` | MongoDB driver for connecting, reading, and upserting |
| `dnspython` | Required by pymongo for `mongodb+srv://` connection strings |
| `fastapi` | REST API framework |
| `uvicorn` | ASGI server for running FastAPI |

---

## Prerequisites

- Python 3.10 or higher
- An [Apify](https://apify.com) account with a valid API token
- A running MongoDB instance (local or MongoDB Atlas)
- Git

---

## Installation

```bash
# Clone the repository
git clone https://github.com/Danialwattoo/Linkedin-Lead-Generation.git
cd Linkedin-Lead-Generation

# Create and activate a virtual environment
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS / Linux

# Install dependencies
pip install -r requirements.txt
```

---

## Configuration

Copy the example environment file and fill in your credentials:

```bash
copy .env.example .env      # Windows
# cp .env.example .env      # macOS / Linux
```

Edit `.env` with your values:

```env
# Apify
APIFY_TOKEN=your_apify_api_token_here
APIFY_ACTOR_ID=harvestapi/linkedin-profile-search

# Search parameters
APIFY_SEARCH_QUERY=Python developer
APIFY_MAX_ITEMS=20
APIFY_TAKE_PAGES=1
APIFY_START_PAGE=1

# MongoDB
MONGO_URI=mongodb://localhost:27017/
MONGO_DB_NAME=linkedin_leads
MONGO_COLLECTION_NAME=normalized_profiles
```

For MongoDB Atlas, use the connection string format:
```
MONGO_URI=mongodb+srv://<user>:<password>@cluster.mongodb.net/
```

---

## Usage

### Run the full pipeline

Executes all three stages (fetch, normalize, store) in sequence:

```bash
python run_pipeline.py
```

### Run individual stages

```bash
# Stage 1 only — fetch profiles from Apify
python -m src.fetch_profiles

# Stage 2 only — normalize data already on disk
python -m src.normalize_profiles

# Stage 3 only — push normalized data to MongoDB
python -m src.save_to_mongodb
```

### Start the API server

```bash
uvicorn src.app:app --reload
```

The API will be available at `http://127.0.0.1:8000`.

---

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Health check — confirms the service is online |
| GET | `/candidates` | List all candidates with pagination and skill filtering |
| GET | `/candidates/{id}` | Retrieve a single candidate by ID |
| POST | `/candidates/search` | Keyword search across all profile fields |
| POST | `/pipeline/trigger` | Trigger the full ingestion pipeline as a background task |

### GET /candidates

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `skip` | int | `0` | Records to skip for pagination |
| `limit` | int | `20` | Maximum records to return (max: 100) |
| `skills` | string | — | Comma-separated skill filter, e.g. `?skills=Python,FastAPI` |

### POST /candidates/search

Request body:

```json
{
  "query": "machine learning engineer with Python experience",
  "limit": 10
}
```

### POST /pipeline/trigger

Triggers all three pipeline stages as a background task and returns immediately without blocking the HTTP connection.

```json
{
  "status": "triggered",
  "message": "Ingestion pipeline is running in the background."
}
```

---

## Data Flow

```
Apify LinkedIn Actor
        |
        v
data/profiles.json                  <-- raw, unstructured output
        |
        v   normalize_profiles.py
data/profiles.normalized.json       <-- cleaned, with embeddingText field
        |
        v   save_to_mongodb.py
MongoDB: linkedin_leads.normalized_profiles
        |
        v
FastAPI /candidates endpoints       <-- query and search via REST API
```

---

## License

MIT — free to use, modify, and distribute.
