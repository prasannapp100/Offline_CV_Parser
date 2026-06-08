import numpy as np
from rank_bm25 import BM25Okapi
from src.utils import clean_text, build_search_document, generate_reason

def rank_candidates(candidates: list, jd_data: dict, top_n: int = 100) -> list:
    """
    Executes an optimized two-pass hybrid ranking strategy.
    BM25 filters for semantic relevancy; behavioral metrics elevate real candidates.
    """
    jd_text = jd_data.get("description", "") + " " + " ".join(jd_data.get("required_skills", []))
    jd_tokens = clean_text(jd_text)
    jd_skills = jd_data.get("required_skills", [])
    
    # Pass 1: Build corpus for text matching
    corpus_tokens = []
    valid_candidates = []
    
    for cand in candidates:
        doc = build_search_document(cand)
        corpus_tokens.append(clean_text(doc))
        valid_candidates.append(cand)
        
    if not valid_candidates:
        return []
        
    # Initialize BM25 search
    bm25 = BM25Okapi(corpus_tokens)
    bm25_scores = bm25.get_scores(jd_tokens)
    
    # Normalize BM25 scores to scale between 0 and 1
    max_bm25 = max(bm25_scores) if max(bm25_scores) > 0 else 1
    normalized_bm25 = [score / max_bm25 for score in bm25_scores]
    
    final_scored_pool = []
    
    # Pass 2: Behavioral / Signal Heuristic Re-ranking
    for idx, cand in enumerate(valid_candidates):
        base_score = normalized_bm25[idx]
        
        # Pull candidate signals
        signals = cand.get("redrob_signals", {})
        completeness = signals.get("profile_completeness_score", 50.0) / 100.0
        is_open = 1.2 if signals.get("open_to_work_flag", False) else 1.0
        verified = 1.1 if (signals.get("verified_email") and signals.get("verified_phone")) else 1.0
        
        # Calculate Skill Match intersections
        cand_skills = {s.get("name").lower(): s for s in cand.get("skills", []) if s.get("name")}
        skill_weights = 0.0
        for skill in jd_skills:
            if skill.lower() in cand_skills:
                skill_weights += 1.0
                # Add incremental boost for advanced proficiency
                if cand_skills[skill.lower()].get("proficiency") in ["advanced", "expert"]:
                    skill_weights += 0.5
                    
        # Multi-factor hybrid composition formula
        # Prevents keyword stuffing by ensuring behavioral signals pull authentic targets ahead
        composite_score = (base_score * 0.5) + (skill_weights * 0.3) + (completeness * 0.2)
        composite_score *= (is_open * verified)
        
        final_scored_pool.append({
            "candidate_id": cand.get("candidate_id"),
            "score": composite_score,
            "data": cand
        })
        
    # Sort by descending composite score
    final_scored_pool.sort(key=lambda x: x["score"], reverse=True)
    
    # Format top N results matching submission layout
    output_results = []
    for rank, item in enumerate(final_scored_pool[:top_n], start=1):
        output_results.append({
            "Candidate id": item["candidate_id"],
            "Rank": rank,
            "Reason(1-2 lines)": generate_reason(item["data"], jd_skills)
        })
        
    return output_results