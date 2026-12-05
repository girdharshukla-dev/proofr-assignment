import json
import os

import httpx2

URL = "https://openrouter.ai/api/v1/chat/completions"

PROMPT = """You extract facts from a CV. The text was parsed from a PDF, so lines may be out of order (for example, dates can appear under the wrong heading).

Return ONLY a JSON object, with no other text, in exactly this shape:
{
  "name": "",
  "email": "",
  "city": "",
  "education": [{"institution": "", "degree": "", "year": null}],
  "experience": [{"company": "", "role": "", "years": ""}],
  "skills": []
}

Rules:
- Use only what is written in the CV. If something is not there, leave it as "" or [] or null. Never guess.
- education.year is the graduation year as an integer, or null.
- experience is jobs, internships and positions held. Do not put personal projects in it.
- skills is a flat list of individual technologies and skills.
- Do not add any fields."""


class LLMUnavailable(Exception):
    pass


class ExtractionFailed(Exception):
    pass


def _str(x):
    return x.strip() if isinstance(x, str) else ""


def _clean(d):
    """Force the model's output into the exact shape the profile table expects."""
    edu = [
        {
            "institution": _str(e.get("institution")),
            "degree": _str(e.get("degree")),
            "year": e.get("year") if isinstance(e.get("year"), int) else None,
        }
        for e in d.get("education", [])
        if isinstance(e, dict)
    ]
    exp = [
        {
            "company": _str(e.get("company")),
            "role": _str(e.get("role")),
            "years": _str(e.get("years")),
        }
        for e in d.get("experience", [])
        if isinstance(e, dict)
    ]
    skills = [
        s.strip() for s in d.get("skills", []) if isinstance(s, str) and s.strip()
    ]
    return {
        "name": _str(d.get("name")),
        "email": _str(d.get("email")),
        "city": _str(d.get("city")),
        "education": edu,
        "experience": exp,
        "skills": skills,
    }


async def extract_profile(cv_text: str) -> dict:
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        raise LLMUnavailable("OPENROUTER_API_KEY is not set")
    model = os.environ.get("OPENROUTER_MODEL", "nvidia/nemotron-3.5-super-vl:free")

    payload = {
        "model": model,
        "temperature": 0,
        "messages": [
            {"role": "system", "content": PROMPT},
            {"role": "user", "content": cv_text[:20000]},
        ],
    }
    try:
        async with httpx2.AsyncClient(timeout=60) as client:
            r = await client.post(
                URL, json=payload, headers={"Authorization": f"Bearer {key}"}
            )
        r.raise_for_status()
        content = r.json()["choices"][0]["message"]["content"]
    except Exception as e:
        raise ExtractionFailed(f"LLM request failed: {e}")

    start, end = content.find("{"), content.rfind("}")
    if start == -1 or end == -1:
        raise ExtractionFailed("Model did not return JSON")
    try:
        return _clean(json.loads(content[start : end + 1]))
    except json.JSONDecodeError:
        raise ExtractionFailed("Model returned invalid JSON")
