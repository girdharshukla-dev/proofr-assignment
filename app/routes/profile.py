from liteparse import LiteParse
from starlette.concurrency import run_in_threadpool
from starlette.responses import JSONResponse
from app.services.cv_parser import extract_profile, LLMUnavailable, ExtractionFailed
import json

from app.db import get_db
from app.services.cv_parser import _clean as clean_profile


MAX_BYTES = 5 * 1024 * 1024  # 5 mb
LIST_FIELDS = ("education", "experience", "skills", "interests", "target_roles")


def pdf_to_text(data: bytes) -> str:
    parser = LiteParse(output_format="markdown")
    return parser.parse(data).text


def error(code, detail, status=400):
    return JSONResponse({"error": code, "detail": detail}, status_code=status)


async def extract(request):
    form = await request.form()
    file = form.get("file")
    if file is None or not hasattr(file, "read"):
        return error("no_file", "Upload a PDF in a form field named 'file'")

    data = await file.read()
    if not data.startswith(b"%PDF"):
        return error("not_pdf", "That file is not a PDF")
    if len(data) > MAX_BYTES:
        return error("too_large", "File is over 5 MB")

    try:
        text = await run_in_threadpool(pdf_to_text, data)
    except Exception as e:
        return error("parse_failed", str(e), status=422)

    try:
        profile = await extract_profile(text)
    except LLMUnavailable as e:
        return error("llm_unavailable", str(e), status=503)
    except ExtractionFailed as e:
        return error("extraction_failed", str(e), status=502)

    return JSONResponse(profile)


def _str_list(x):
    return (
        [s.strip() for s in x if isinstance(s, str) and s.strip()]
        if isinstance(x, list)
        else []
    )


async def save_profile(request):
    try:
        body = await request.json()
    except Exception:
        return error("bad_json", "Request body must be valid JSON")
    if not isinstance(body, dict):
        return error("bad_json", "Request body must be a JSON object")

    p = clean_profile(body)  # name, email, city, education, experience, skills
    p["interests"] = _str_list(body.get("interests"))
    p["target_roles"] = _str_list(body.get("target_roles"))

    if not p["name"]:
        return error("name_required", "Name is required", status=422)

    with get_db() as conn:
        conn.execute(
            """INSERT INTO profile
               (id, name, email, city, education, experience, skills, interests, target_roles)
               VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(id) DO UPDATE SET
                 name=excluded.name, email=excluded.email, city=excluded.city,
                 education=excluded.education, experience=excluded.experience,
                 skills=excluded.skills, interests=excluded.interests,
                 target_roles=excluded.target_roles,
                 updated_at=datetime('now')""",
            (
                p["name"],
                p["email"],
                p["city"],
                json.dumps(p["education"]),
                json.dumps(p["experience"]),
                json.dumps(p["skills"]),
                json.dumps(p["interests"]),
                json.dumps(p["target_roles"]),
            ),
        )
    return JSONResponse({"profile_id": 1, "status": "saved"})


async def get_profile(request):
    with get_db() as conn:
        row = conn.execute("SELECT * FROM profile WHERE id = 1").fetchone()
    if row is None:
        return error("profile_not_found", "Save a profile first", status=404)

    p = dict(row)
    for f in LIST_FIELDS:
        p[f] = json.loads(p[f])
    p["profile_id"] = p.pop("id")
    return JSONResponse(p)
