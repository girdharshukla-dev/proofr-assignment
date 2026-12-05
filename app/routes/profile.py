from liteparse import LiteParse
from starlette.concurrency import run_in_threadpool
from starlette.responses import JSONResponse

MAX_BYTES = 5 * 1024 * 1024  # 5 MB is plenty for a CV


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

    return JSONResponse({"text": text})
