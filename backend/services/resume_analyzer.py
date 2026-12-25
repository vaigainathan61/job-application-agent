from backend.services import ai

RESUME_PARSE_SYSTEM_PROMPT = """You are an expert resume parser. Extract structured information from the
resume text provided and return ONLY a JSON object with exactly these keys:
- "skills": list of technical and soft skills mentioned
- "education": list of education entries with degree, institution, and year
- "projects": list of projects with name, description, and technologies
- "experience": list of work experience with title, company, and duration
- "certifications": list of certifications
- "summary": one-paragraph professional summary
Do not invent any information that is not present in the resume."""

JOB_ANALYSIS_SYSTEM_PROMPT = """You are an ATS (Applicant Tracking System) expert. Compare the
resume with the job description and return ONLY a JSON object with exactly these keys:
- "ats_score": integer from 0 to 100 for overall keyword and qualification match
- "required_skills_match": integer from 0 to 100
- "experience_match": integer from 0 to 100
- "matched_skills": list of skills present in both resume and job description
- "missing_keywords": list of important keywords from the job description missing in the resume
- "recommendation": one of "suitable", "marginal", or "not_suitable"
- "reasoning": short explanation of the score
Be honest and conservative. Never invent qualifications."""


def parse_resume_profile(resume_text: str) -> dict:
    messages = [
        {"role": "system", "content": RESUME_PARSE_SYSTEM_PROMPT},
        {"role": "user", "content": f"Resume text:\n\n{resume_text}"},
    ]
    return ai.chat_completion(messages, json_mode=True)


def analyze_resume_against_job(
    resume_text: str, job_title: str, job_description: str
) -> dict:
    messages = [
        {"role": "system", "content": JOB_ANALYSIS_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                f"Job title: {job_title}\n\n"
                f"Job description:\n{job_description}\n\n"
                f"Resume text:\n{resume_text}"
            ),
        },
    ]
    return ai.chat_completion(messages, json_mode=True)
