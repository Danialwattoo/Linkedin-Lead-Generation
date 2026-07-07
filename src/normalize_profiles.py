import json
from pathlib import Path

from src.utils import as_list, clean_text

INPUT_PATH = Path("data") / "profiles.json"
OUTPUT_PATH = Path("data") / "profiles.normalized.json"


def normalize_skills(skills):
    result = []
    for skill in as_list(skills):
        if isinstance(skill, str):
            name = skill
        elif isinstance(skill, dict):
            name = skill.get("name") or skill.get("title") or skill.get("skill")
        else:
            name = None

        name = clean_text(name)
        if name:
            result.append(name)

    return result


def normalize_experience(experience):
    result = []
    for item in as_list(experience):
        if not isinstance(item, dict):
            continue

        normalized = {
            "title": clean_text(item.get("position") or item.get("title") or item.get("role")),
            "company": clean_text(
                item.get("companyName") or item.get("company") or item.get("organization")
            ),
            "duration": clean_text(item.get("duration") or item.get("dateRange")),
            "location": clean_text(item.get("location")),
            "description": clean_text(item.get("description")),
            "skills": normalize_skills(item.get("skills")),
        }

        if normalized["title"] or normalized["company"] or normalized["description"]:
            result.append(normalized)

    return result


def normalize_education(education):
    result = []
    for item in as_list(education):
        if not isinstance(item, dict):
            continue

        normalized = {
            "school": clean_text(item.get("schoolName") or item.get("school") or item.get("institution")),
            "degree": clean_text(item.get("degreeName") or item.get("degree")),
            "field": clean_text(item.get("fieldOfStudy") or item.get("field")),
            "duration": clean_text(item.get("duration") or item.get("dateRange")),
        }

        if normalized["school"] or normalized["degree"] or normalized["field"]:
            result.append(normalized)

    return result


def build_embedding_text(profile):
    sections = []
    
    if name := clean_text(profile.get("name")):
        sections.append(f"Name: {name}")
    if title := clean_text(profile.get("title")):
        sections.append(f"Title: {title}")
    if location := clean_text(profile.get("location")):
        sections.append(f"Location: {location}")
    if summary := clean_text(profile.get("summary")):
        sections.append(f"Summary: {summary}")
        
    skills = [clean_text(s) for s in (profile.get("skills") or []) if clean_text(s)]
    if skills:
        sections.append(f"Skills: {', '.join(skills)}")

    experience = profile.get("experience") or []
    if experience:
        experience_text = []
        for item in experience:
            parts = []
            if job_title := clean_text(item.get("title")):
                parts.append(job_title)
            if company := clean_text(item.get("company")):
                parts.append(f"at {company}")
            if duration := clean_text(item.get("duration")):
                parts.append(f"for {duration}")
            if desc := clean_text(item.get("description")):
                parts.append(desc)
            if parts:
                experience_text.append(" ".join(parts))
        if experience_text:
            sections.append(f"Experience: {'; '.join(experience_text)}")

    education = profile.get("education") or []
    if education:
        education_text = []
        for item in education:
            parts = []
            if degree := clean_text(item.get("degree")):
                parts.append(degree)
            if field := clean_text(item.get("field")):
                parts.append(field)
            if school := clean_text(item.get("school")):
                parts.append(school)
            if parts:
                education_text.append(" ".join(parts))
        if education_text:
            sections.append(f"Education: {'; '.join(education_text)}")

    return "\n".join(sections)


def normalize_profile(profile):
    normalized = {
        "id": clean_text(profile.get("id")),
        "name": clean_text(profile.get("name")),
        "title": clean_text(profile.get("title")),
        "location": clean_text(profile.get("location")),
        "summary": clean_text(profile.get("summary")),
        "skills": normalize_skills(profile.get("skills")),
        "experience": normalize_experience(profile.get("experience")),
        "education": normalize_education(profile.get("education")),
        "profileUrl": clean_text(profile.get("profileUrl")),
    }
    normalized["embeddingText"] = build_embedding_text(normalized)
    return normalized


def main():
    if not INPUT_PATH.exists():
        print(f"Error: Raw profile file not found at {INPUT_PATH.resolve()}")
        print("Please run 'python src/fetch_profiles.py' first to fetch profiles.")
        return

    raw_profiles = json.loads(INPUT_PATH.read_text(encoding="utf-8"))
    normalized_profiles = [normalize_profile(profile) for profile in raw_profiles]

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(
        json.dumps(normalized_profiles, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print(f"Normalized {len(normalized_profiles)} profiles.")
    print(f"Saved {OUTPUT_PATH.resolve()}")


if __name__ == "__main__":
    main()
