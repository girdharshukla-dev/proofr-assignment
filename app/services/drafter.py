import json
import os

import httpx2

from app.services.cv_parser import ExtractionFailed, LLMUnavailable

URL = "https://openrouter.ai/api/v1/chat/completions"

PROMPT = """You write short, genuine cold emails from a job seeker to a startup founder.

Write the email in the sender's own voice, in plain text, under 120 words. Be specific, warm and direct. Ask for a short conversation or advice, not a job. Sign off with the sender's name.

You are given the sender, the recipient, their company, and things they have in common. Use only the information given. Do not invent facts about either person or the company.

Return ONLY a JSON object, with no other text: {"subject": "", "body": ""}"""


async def write_email(context: dict) -> dict:
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        raise LLMUnavailable("OPENROUTER_API_KEY is not set")
    model = os.environ.get("OPENROUTER_MODEL", "nvidia/nemotron-3.5-super-vl:free")

    payload = {
        "model": model,
        "temperature": 0.7,
        "messages": [
            {"role": "system", "content": PROMPT},
            {"role": "user", "content": json.dumps(context, ensure_ascii=False)},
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
        data = json.loads(content[start : end + 1])
    except json.JSONDecodeError:
        raise ExtractionFailed("Model returned invalid JSON")

    subject, body = data.get("subject"), data.get("body")
    if not (
        isinstance(subject, str)
        and isinstance(body, str)
        and subject.strip()
        and body.strip()
    ):
        raise ExtractionFailed("Model reply was missing a subject or body")
    return {"subject": subject.strip(), "body": body.strip()}
