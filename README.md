# Candidate Ingestion & AI Search Pipeline

An automated, end-to-end talent acquisition pipeline. This project harvests candidate data from LinkedIn, cleans and normalizes it, stores it in MongoDB, and exposes a high-accuracy semantic search engine powered by vector embeddings and Qdrant.

---

## 🏗️ System Overview

The system is structured as two independent modules:
1. **`PFProjects` (Current Directory)**: LinkedIn profile scraping, text cleaning, data normalization, and MongoDB storage.
2. **`CandidateSearch` (Sibling Directory)**: GPU-accelerated embedding generation (`multi-qa-mpnet-base-dot-v1`), local/cloud Qdrant vector database storage, and a FastAPI similarity search endpoint.

```
                           [ Pipeline Orchestrator ]
                                       │
      ┌────────────────────────────────┴────────────────────────────────┐
      ▼ (Module 1: Ingestion)                                           ▼ (Module 2: AI Search)
[ LinkedIn Ingestion ]                                          [ CandidateSearch ]
  ├── 1. Fetch from Apify                                         ├── 1. Read MongoDB Profiles
  ├── 2. Normalize text/data                                      ├── 2. Encode to 768-D vectors (GPU)
  └── 3. Upsert to MongoDB                                        └── 3. Query Qdrant with Job Descriptions
```

---

## 🔧 Module 1: Ingestion Pipeline Setup (`PFProjects`)

### 1. Installation
Create your virtual environment and install scraping dependencies:
```powershell
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Environment Variables
Create a `.env` file in the root directory:
```env
APIFY_TOKEN=your_apify_api_token_here
APIFY_ACTOR_ID=harvestapi/linkedin-profile-search

# MongoDB Credentials
MONGO_URI=mongodb://localhost:27017/
MONGO_DB_NAME=linkedin_leads
MONGO_COLLECTION_NAME=normalized_profiles
```

### 3. Run the Ingestion Pipeline
To scrape LinkedIn, clean profiles, and upsert records into MongoDB:
```bash
python run_pipeline.py
```
*Note: Use `python run_pipeline.py --fast` to skip scraping and process local cache JSON files.*

---

## 🧠 Module 2: Semantic Matching Setup (`CandidateSearch`)

Navigate to the `CandidateSearch` folder and set up the vector database and search server.

```bash
cd CandidateSearch
```

### 1. GPU Acceleration Setup (GTX 1660 Ti support)
Install CUDA-enabled PyTorch without filling up your system `C:` drive cache:
```powershell
# Redirect temp files to F: drive
mkdir F:\temp
$env:TEMP = "F:\temp"
$env:TMP = "F:\temp"

# Install dependencies
pip install torch --index-url https://download.pytorch.org/whl/cu121 --no-cache-dir
pip install -r requirements.txt
```

### 2. Index Candidates into Qdrant
```bash
python index_profiles.py
```

### 3. Query via FastAPI Server
```bash
python -m uvicorn api:app --reload
```
API docs will be available at `http://127.0.0.1:8000/docs`.

---

## 📁 Repository File Tree

```
f:\PFProjects\
├── run_pipeline.py         # Ingestion master pipeline runner
├── requirements.txt        # Ingestion dependency definitions
├── data/                   # Temporary cache directory for scraped JSONs
├── src/                    
│   ├── fetch_profiles.py   # Trigger Apify search actor
│   ├── normalize_profiles.py # Clear text noise and construct embedding text
│   ├── save_to_mongodb.py  # Connect and upsert profiles to MongoDB
│   └── app.py              # Ingestion API server
│
└── CandidateSearch/        # Standalone Semantic Search Module
    ├── requirements.txt    # PyTorch, Qdrant client, and FastAPI
    ├── db.py               # Shared MongoDB & Qdrant database clients
    ├── index_profiles.py   # Pushes candidate vectors to Qdrant Cloud
    ├── search.py           # Command-line query testing script
    └── api.py              # Semantic matching server
```
