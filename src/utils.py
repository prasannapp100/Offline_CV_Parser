import re

def clean_text(text: str) -> list:
    """Minimal, rapid tokenization for BM25 ingestion."""
    if not text:
        return []
    # Lowercase and extract alphanumeric tokens
    return re.findall(r'\b\w+\b', text.lower())

def build_search_document(candidate: dict) -> str:
    """Flattens targeted fields of a CV JSON into a single dense text string."""
    profile = candidate.get("profile", {})
    skills = candidate.get("skills", [])
    career = candidate.get("career_history", [])
    
    # Extract structural components
    headline = profile.get("headline", "")
    summary = profile.get("summary", "")
    skill_names = " ".join([s.get("name", "") for s in skills])
    job_titles = " ".join([j.get("title", "") for j in career])
    job_descs = " ".join([j.get("description", "") for j in career if j.get("description")])
    
    return f"{headline} {summary} {skill_names} {job_titles} {job_descs}"

def generate_reason(candidate: dict, top_skills: list) -> str:
    """Generates a highly structured 1-2 line reason strictly through deterministic rules."""
    profile = candidate.get("profile", {})
    yoe = profile.get("years_of_experience", 0)
    title = profile.get("current_title", "Professional")
    
    matched = [s.get("name") for s in candidate.get("skills", []) if s.get("name") in top_skills][:2]
    skills_str = ", ".join(matched) if matched else "core domain tools"
    
    return f"Strong alignment as a {title} with {yoe} YOE. Demonstrates validated proficiency matching standard requirements in {skills_str}."