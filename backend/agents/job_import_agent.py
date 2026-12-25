from backend.services import ai

JOB_EXTRACTION_SYSTEM_PROMPT = """You are a job posting parser. Extract structured details
from the job posting text provided and return ONLY a JSON object with exactly these keys:
- "company_name": string
- "job_title": string
- "location": string or null
- "salary": string or null (e.g. "3-8 LPA" or "10 USD/hour")
- "job_type": string or null (e.g. "Full-time", "Internship")
- "work_mode": string or null (e.g. "Remote", "Hybrid", "On-site")
Use null for any field not stated in the posting. Do not invent information."""


def extract_job_details(url: str, description_text: str) -> dict:
    messages = [
        {"role": "system", "content": JOB_EXTRACTION_SYSTEM_PROMPT},
        {
            "role": "user",
            "content": f"Job posting URL: {url}\n\nPosting text:\n{description_text}",
        },
    ]
    return ai.chat_completion(messages, json_mode=True)
