from backend.services import ai
from backend.services.ai import AIError

TAILORED_RESUME_SYSTEM_PROMPT = """You are an expert ATS resume writer. Rewrite the resume
for the target job using ONLY facts from the original resume. Return ONLY a JSON object
with a single key "content" containing the full tailored resume as plain text with clear
sections: Professional Summary, Skills, Projects, Experience, Education, Certifications.
Rules: never invent experience, skills, certifications, or achievements; naturally include
relevant keywords from the job description; emphasize the most relevant skills and projects;
keep simple ATS-friendly formatting with no tables or columns."""

COVER_LETTER_SYSTEM_PROMPT = """You are an expert cover letter writer. Write a professional
cover letter for the candidate applying to the job. Return ONLY a JSON object with a single
key "content" containing the cover letter as plain text. Include the company name, job title,
relevant skills and projects from the resume, genuine interest in the company, a professional
introduction, and a closing statement. Use only facts from the resume; never invent
qualifications."""


def generate_tailored_resume(
    resume_text: str, job_title: str, company_name: str, job_description: str
) -> str:
    messages = [
        {"role": "system", "content": TAILORED_RESUME_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                f"Target job: {job_title} at {company_name}\n\n"
                f"Job description:\n{job_description}\n\n"
                f"Original resume:\n{resume_text}"
            ),
        },
    ]
    result = ai.chat_completion(messages, json_mode=True)
    content = result.get("content")
    if not content:
        raise AIError("AI did not return resume content")
    return content


def generate_cover_letter(
    user_name: str,
    resume_text: str,
    job_title: str,
    company_name: str,
    job_description: str,
) -> str:
    messages = [
        {"role": "system", "content": COVER_LETTER_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                f"Candidate name: {user_name}\n"
                f"Target job: {job_title} at {company_name}\n\n"
                f"Job description:\n{job_description}\n\n"
                f"Resume:\n{resume_text}"
            ),
        },
    ]
    result = ai.chat_completion(messages, json_mode=True)
    content = result.get("content")
    if not content:
        raise AIError("AI did not return cover letter content")
    return content
