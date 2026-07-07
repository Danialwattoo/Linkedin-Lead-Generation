import json
import os
import sys
from pathlib import Path
from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, PyMongoError

load_dotenv()

def main():
    input_path = Path("data") / "profiles.normalized.json"
    if not input_path.exists():
        print(f"Error: {input_path} not found. Run normalization first.")
        sys.exit(1)

    mongo_uri = os.getenv("MONGO_URI")
    db_name = os.getenv("MONGO_DB_NAME", "linkedin_leads")
    coll_name = os.getenv("MONGO_COLLECTION_NAME", "normalized_profiles")

    if not mongo_uri:
        print("Error: MONGO_URI env variable is missing.")
        sys.exit(1)

    try:
        with open(input_path, "r", encoding="utf-8") as f:
            profiles = json.load(f)
    except Exception as e:
        print(f"Failed to load JSON data: {e}")
        sys.exit(1)

    if not profiles:
        print("No profiles to import.")
        return

    print("Connecting to MongoDB...")
    try:
        # Short timeout to fail fast if DB is offline
        client = MongoClient(mongo_uri, serverSelectionTimeoutMS=5000)
        client.admin.command("ping")
    except ConnectionFailure:
        print(f"Connection failure: Check if MongoDB is running at {mongo_uri}")
        sys.exit(1)
    except Exception as e:
        print(f"Database error: {e}")
        sys.exit(1)

    db = client[db_name]
    collection = db[coll_name]

    print(f"Importing {len(profiles)} records into {db_name}.{coll_name}...")
    
    count = 0
    for profile in profiles:
        p_id = profile.get("id")
        if not p_id:
            continue
        try:
            # Upsert using 'id' as key to prevent duplicates
            collection.update_one({"id": p_id}, {"$set": profile}, upsert=True)
            count += 1
        except PyMongoError as e:
            print(f"Failed to import profile {p_id}: {e}")

    total_count = collection.count_documents({})
    print(f"Successfully processed {count}/{len(profiles)} records.")
    print(f"Total records in MongoDB collection: {total_count}")
    client.close()

if __name__ == "__main__":
    main()
