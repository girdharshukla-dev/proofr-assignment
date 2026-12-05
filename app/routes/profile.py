from liteparse import LiteParse
from starlette.concurrency import run_in_threadpool
from starlette.responses import JSONResponse
from app.services.cv_parser import extract_profile, LLMUnavailable, ExtractionFailed
import json

from app.db import get_db
from app.services.cv_parser import _clean as clean_profile


MAX_BYTES = 5 * 1024 * 1024  # 5 mb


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
