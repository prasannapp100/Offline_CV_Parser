import json
import os
import time
import pandas as pd
from docx import Document  # Importing python-docx

from src.honeypot_filter import is_honeypot
from src.ranker import rank_candidates

def extract_text_from_docx(docx_path: str) -> str:
    """Extracts all raw paragraph and table text from a docx file safely."""
    doc = Document(docx_path)
    full_text = []
    
    # 1. Grab all text from paragraphs
    for para in doc.paragraphs:
        if para.text.strip():
            full_text.append(para.text.strip())
            
    # 2. Grab text inside tables (if any skills or requirements are listed in tables)
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                if cell.text.strip():
                    full_text.append(cell.text.strip())
                    
    return "\n".join(full_text)

def parse_jd_text_to_dict(jd_text: str) -> dict:
    """
    Converts raw JD text into the structured dictionary expected by the ranker.
    Extracts explicit technical keywords to pass as 'required_skills'.
    """
    # Since we can't use an external LLM, we extract skills via standard keyword matching.
    # You can expand this common tech list based on your target hackathon domain roles.
    common_skills_universe = [
        "python", "sql", "spark", "airflow", "snowflake", "dbt", "kafka", "aws", "gcp",
        "react", "typescript", "javascript", "flask", "bentoml", "milvus", "gans", "nlp", 
        "llms", "lora", "pytorch", "tensorflow", "kubernetes", "docker", "java", "c++"
    ]
    
    found_skills = []
    jd_text_lower = jd_text.lower()
    
    for skill in common_skills_universe:
        # Match with boundary check to avoid partial word substring hits
        if f" {skill} " in f" {jd_text_lower} " or f"\n{skill}" in jd_text_lower:
            found_skills.append(skill)
            
    return {
        "description": jd_text,
        "required_skills": found_skills
    }

def run_pipeline(jsonl_path: str, jd_docx_path: str, output_path: str):
    start_time = time.time()
    print("🚀 Initializing offline high-speed JD-CV Matcher...")
    
    # 1. Read Job Description from DOCX instead of JSON
    if not os.path.exists(jd_docx_path):
        print(f"❌ Error: JD Docx file not found at {jd_docx_path}")
        return
        
    print("📄 Parsing Job Description Docx file...")
    raw_jd_text = extract_text_from_docx(jd_docx_path)
    jd_data = parse_jd_text_to_dict(raw_jd_text)
    print(f"🎯 Extracted requirements focus keywords: {jd_data['required_skills']}")
        
    # 2. Stream and clean candidates (Filters out RAM bloat + Honeypots on-the-fly)
    processed_candidates = []
    honeypots_eliminated = 0
    total_rows = 0
    
    print("📥 Processing candidate data repository...")
    with open(jsonl_path, "r", encoding="utf-8") as file:
        for line in file:
            total_rows += 1
            if not line.strip():
                continue
            candidate = json.loads(line)
            
            # Honeypot circuit-breaker
            if is_honeypot(candidate):
                honeypots_eliminated += 1
                continue
                
            processed_candidates.append(candidate)
            
    print(f"📊 Total Rows Parsed: {total_rows}")
    print(f"🛡️  Honeypot Profiles Neutralized: {honeypots_eliminated}")
    print(f"💼 Viable Profiles Moving to Ingestion: {len(processed_candidates)}")
    
    # 3. Compute Ranking Matrix
    print("⚡ Scoring and ranking candidates via hybrid lexical matrix...")
    top_100_results = rank_candidates(processed_candidates, jd_data, top_n=100)
    
    # 4. Export to standard CSV structure
    df_out = pd.DataFrame(top_100_results)
    df_out.to_csv(output_path, index=False)
    
    duration = time.time() - start_time
    print(f"🏆 Top 100 CSV generated successfully at: '{output_path}'")
    print(f"⏱️  Total Pipeline Run Time: {duration:.2f} seconds")

if __name__ == "__main__":
    JSONL_FILE_PATH = "data/candidates.jsonl"
    JD_DOCX_PATH = "data/job_description.docx"  # Updated file path pointer
    OUTPUT_CSV_PATH = "output.csv"
    
    if os.path.exists(JSONL_FILE_PATH) and os.path.exists(JD_DOCX_PATH):
        run_pipeline(JSONL_FILE_PATH, JD_DOCX_PATH, OUTPUT_CSV_PATH)
    else:
        print("❌ Error: Missing candidate JSONL or target JD DOCX file inside the data/ directory.")