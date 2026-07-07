import json
import os
from pathlib import Path

from apify_client import ApifyClient
from dotenv import load_dotenv


load_dotenv()


def read_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return default
    return int(value)


def clean_text(value):
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def get_location(item: dict):
    location = item.get("location")
    if isinstance(location, dict):
        parsed = location.get("parsed")
        if isinstance(parsed, dict) and parsed.get("text"):
            return parsed.get("text")
        return location.get("linkedinText") or location.get("text")
    return location


def normalize_profile(item: dict) -> dict:
    first_name = item.get("firstName") or ""
    last_name = item.get("lastName") or ""
    full_name = f"{first_name} {last_name}".strip()

    return {
        "id": item.get("id")
        or item.get("profileId")
        or item.get("publicIdentifier")
        or item.get("url")
        or item.get("profileUrl")
        or item.get("linkedinUrl"),
        "name": item.get("name") or item.get("fullName") or full_name or None,
        "title": item.get("title") or item.get("headline") or item.get("currentPosition"),
        "location": clean_text(get_location(item)),
        "summary": item.get("summary") or item.get("about") or item.get("description"),
        "skills": item.get("skills") or [],
        "experience": item.get("experience") or item.get("positions") or [],
        "education": item.get("education") or [],
        "profileUrl": item.get("profileUrl") or item.get("linkedinUrl") or item.get("url"),
        "raw": item,
    }


def main():
    token = os.getenv("APIFY_TOKEN")
    actor_id = os.getenv("APIFY_ACTOR_ID")

    if not token:
        raise RuntimeError("Missing APIFY_TOKEN. Create .env from .env.example.")
    if not actor_id:
        raise RuntimeError("Missing APIFY_ACTOR_ID. Use an actor you are authorized to run.")

    run_input = {
        "searchQuery": os.getenv("APIFY_SEARCH_QUERY", "Python developer"),
        "profileScraperMode": os.getenv("APIFY_PROFILE_SCRAPER_MODE", "Full"),
        "takePages": read_int("APIFY_TAKE_PAGES", 1),
        "maxItems": read_int("APIFY_MAX_ITEMS", 20),
        "startPage": read_int("APIFY_START_PAGE", 1),
    }

    client = ApifyClient(token)

    print(f"Running Apify actor: {actor_id}")
    print(f"Search query: {run_input['searchQuery']}")

    actor_info = client.actor(actor_id).get()
    if not actor_info:
        raise RuntimeError(
            f'Apify actor "{actor_id}" was not found or is not accessible with this API token.'
        )

    print(f"Actor found: {actor_info.get('name') or actor_id}")

    run = client.actor(actor_id).call(run_input=run_input)
    items = list(client.dataset(run["defaultDatasetId"]).iterate_items())
    profiles = [normalize_profile(item) for item in items]

    output_dir = Path("data")
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "profiles.json"
    output_path.write_text(json.dumps(profiles, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Fetched {len(profiles)} profiles.")
    print(f"Saved normalized data to {output_path.resolve()}")


if __name__ == "__main__":
    main()
