import json
import re
from pathlib import Path


INPUT_PATH = Path("data") / "profiles.json"
OUTPUT_PATH = Path("data") / "profiles.normalized.json"


def clean_text(value):
    if value is None:
        return None
    text = re.sub(r"\s+", " ", str(value)).strip()
    return text or None


def as_list(value):
    if not value:
        return []
    return value if isinstance(value, list) else [value]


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
    sections = [
        f"Name: {profile.get('name') or ''}",
        f"Title: {profile.get('title') or ''}",
        f"Location: {profile.get('location') or ''}",
        f"Summary: {profile.get('summary') or ''}",
        f"Skills: {', '.join(profile.get('skills') or [])}",
    ]

    experience = profile.get("experience") or []
    if experience:
        experience_text = []
        for item in experience:
            parts = [
                item.get("title"),
                f"at {item.get('company')}" if item.get("company") else None,
                f"for {item.get('duration')}" if item.get("duration") else None,
                item.get("description"),
            ]
            experience_text.append(" ".join(part for part in parts if part))
        sections.append(f"Experience: {'; '.join(experience_text)}")

    education = profile.get("education") or []
    if education:
        education_text = []
        for item in education:
            text = " ".join(
                part for part in [item.get("degree"), item.get("field"), item.get("school")] if part
            )
            if text:
                education_text.append(text)
        sections.append(f"Education: {'; '.join(education_text)}")

    return "\n".join(section for section in (clean_text(section) for section in sections) if section)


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
