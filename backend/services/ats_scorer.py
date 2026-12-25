import re

STOPWORDS = set(
    """a an and are as at be been but by can could did do does for from had has have he
    her hers him his how i if in into is it its me more most my no not of on or our ours
    she so than that the their theirs them they this those to too under until up us was
    we were what when where which while who whom why will with you your yours""".split()
)


def extract_keywords(text: str) -> set[str]:
    words = re.findall(r"[a-zA-Z][a-zA-Z+#.]{1,}", text.lower())
    return {word for word in words if len(word) > 2 and word not in STOPWORDS}


def keyword_score(resume_text: str, job_text: str) -> dict:
    job_keywords = extract_keywords(job_text)
    resume_keywords = extract_keywords(resume_text)
    if not job_keywords:
        return {"score": 0.0, "matched_keywords": [], "missing_keywords": []}
    matched = job_keywords & resume_keywords
    score = round(100.0 * len(matched) / len(job_keywords), 1)
    return {
        "score": score,
        "matched_keywords": sorted(matched),
        "missing_keywords": sorted(job_keywords - matched),
    }
