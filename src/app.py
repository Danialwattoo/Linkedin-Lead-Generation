import os
import subprocess
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Query, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(
    title="LinkedIn Lead Generation & Candidate Search API",
    description="API for ingesting, normalizing, and searching candidate profile leads.",
    version="1.0.0"
)

# Enable CORS for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database Connection Helper
def get_db_collection():
    mongo_uri = os.getenv("MONGO_URI")
    db_name = os.getenv("MONGO_DB_NAME", "linkedin_leads")
    coll_name = os.getenv("MONGO_COLLECTION_NAME", "normalized_profiles")
    
    if not mongo_uri:
        raise HTTPException(status_code=500, detail="MONGO_URI not configured in server environment.")
    
    try:
        client = MongoClient(mongo_uri, serverSelectionTimeoutMS=2000)
        return client, client[db_name][coll_name]
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database connection error: {str(e)}")

# Pydantic Schemas for Input Validation / Response Formatting
class EducationSchema(BaseModel):
    school: Optional[str] = None
    degree: Optional[str] = None
    field: Optional[str] = None
    duration: Optional[str] = None

class ExperienceSchema(BaseModel):
    title: Optional[str] = None
    company: Optional[str] = None
    duration: Optional[str] = None
    location: Optional[str] = None
    description: Optional[str] = None
    skills: List[str] = []

class CandidateSchema(BaseModel):
    id: str
    name: Optional[str] = None
    title: Optional[str] = None
    location: Optional[str] = None
    summary: Optional[str] = None
    skills: List[str] = []
    experience: List[ExperienceSchema] = []
    education: List[EducationSchema] = []
    profileUrl: Optional[str] = None
    embeddingText: Optional[str] = None

class SearchQuerySchema(BaseModel):
    query: str = Field(..., example="Python developer with machine learning experience")
    limit: int = Field(default=5, ge=1, le=50)

# Endpoints
@app.get("/")
def root():
    return {
        "status": "online",
        "service": "Candidate Ingestion and Search API",
        "mongodb_configured": bool(os.getenv("MONGO_URI"))
    }

@app.get("/candidates", response_model=List[CandidateSchema])
def list_candidates(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    skills: Optional[str] = Query(default=None, description="Comma-separated list of skills to filter by")
):
    """
    Get all normalized candidate profiles from MongoDB.
    Allows filtering by skills (e.g. ?skills=Python,FastAPI).
    """
    client, collection = get_db_collection()
    query_filter = {}

    if skills:
        skill_list = [s.strip() for s in skills.split(",") if s.strip()]
        # Matches if all requested skills are present in candidate's skills array
        query_filter["skills"] = {"$all": skill_list}

    try:
        # Exclude MongoDB internal '_id' in response mapping
        results = list(collection.find(query_filter, {"_id": 0}).skip(skip).limit(limit))
        return results
    finally:
        client.close()

@app.get("/candidates/{candidate_id}", response_model=CandidateSchema)
def get_candidate(candidate_id: str):
    """
    Fetch a single candidate profile by their unique ID/URL.
    """
    client, collection = get_db_collection()
    try:
        candidate = collection.find_one({"id": candidate_id}, {"_id": 0})
        if not candidate:
            raise HTTPException(status_code=404, detail="Candidate not found.")
        return candidate
    finally:
        client.close()

@app.post("/candidates/search")
def search_candidates(search: SearchQuerySchema):
    """
    Perform query matching on candidates.
    
    NOTE FOR LATER EMBEDDING INTEGRATION:
    When you build your semantic embedding search later:
    1. Call your embedding generator model on `search.query` to get a query_vector.
    2. Perform a cosine similarity search between query_vector and each candidate's embeddingText vector.
    3. Return candidate documents sorted by similarity score.
    """
    client, collection = get_db_collection()
    
    try:
        # For now, we fallback to a simple case-insensitive text search on 'embeddingText'
        search_regex = f".*{search.query}.*"
        query = {
            "$or": [
                {"embeddingText": {"$regex": search_regex, "$options": "i"}},
                {"skills": {"$regex": search_regex, "$options": "i"}},
                {"title": {"$regex": search_regex, "$options": "i"}}
            ]
        }
        
        results = list(collection.find(query, {"_id": 0}).limit(search.limit))
        return {
            "query": search.query,
            "results_count": len(results),
            "results": results,
            "search_mode": "keyword_fallback (embeddings integration placeholder)"
        }
    finally:
        client.close()

# Background task to run pipeline
def execute_pipeline():
    try:
        # Run using Python interpreter (supporting virtual envs)
        import sys
        subprocess.run([sys.executable, "run_pipeline.py"], check=True)
        print("Background pipeline completed successfully.")
    except Exception as e:
        print(f"Background pipeline failed: {e}")

@app.post("/pipeline/trigger")
def trigger_pipeline(background_tasks: BackgroundTasks):
    """
    Trigger the entire ingestion, normalization, and MongoDB import pipeline in the background.
    This prevents blocking the HTTP connection.
    """
    background_tasks.add_task(execute_pipeline)
    return {
        "status": "triggered",
        "message": "Ingestion pipeline is running in the background."
    }
