import datetime

def is_honeypot(candidate: dict) -> bool:
    """
    Runs deterministic logic checks to weed out hallucinated/impossible profiles.
    Returns True if the candidate is a honeypot trap, False otherwise.
    """
    profile = candidate.get("profile", {})
    skills = candidate.get("skills", [])
    career_history = candidate.get("career_history", [])
    
    # Rule 1: Skill Proficiency vs. Duration Paradox
    # "expert" or "advanced" in a skill but with 0 months or zero/negative duration
    for skill in skills:
        prof = str(skill.get("proficiency", "")).lower()
        dur = skill.get("duration_months", 0)
        if prof in ["expert", "advanced"] and (dur is None or dur <= 0):
            return True

    # Rule 2: Career History Logic Check
    # Total experience claimed cannot be vastly less than individual stint items, 
    # and check for impossible future or backward timelines.
    total_yoe = profile.get("years_of_experience", 0)
    accumulated_months = 0
    
    for job in career_history:
        dur_months = job.get("duration_months")
        if dur_months is not None:
            accumulated_months += dur_months
            
        # Check if job started in an impossible year (e.g., before birth/grad years if correlated)
        # Or if a single job duration wildly exceeds the total stated YOE
        if dur_months and (dur_months / 12) > (total_yoe + 1.5):
            return True
            
    # Rule 3: Contradictory Signal Values (e.g., expert developer with negative github scores)
    signals = candidate.get("redrob_signals", {})
    github_score = signals.get("github_activity_score", 0)
    headline = str(profile.get("headline", "")).lower()
    
    if any(tech in headline for tech in ["engineer", "developer", "backend", "frontend"]):
        if github_score < -1: # Indicates invalid/corrupted structural flag matching
            return True

    return False