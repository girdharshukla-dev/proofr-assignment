from pathlib import Path

from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles
from starlette.templating import Jinja2Templates
from contextlib import asynccontextmanager
from app.routes.profile import extract, save_profile, get_profile

from app.db import init_db

BASE = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=BASE / "templates")


async def health(request):
    return JSONResponse({"status": "ok"})


async def home(request):
    return templates.TemplateResponse(request, "index.html", {})


routes = [
    Route("/health", health),
    Route("/", home),
    Route("/api/profile/extract", extract, methods=["POST"]),
    Route("/api/profile", save_profile, methods=["POST"]),
    Route("/api/profile", get_profile, methods=["GET"]),
    Mount("/static", StaticFiles(directory=BASE / "static"), name="static"),
]


@asynccontextmanager
async def lifespan(app):
    init_db()  # runs once when the server starts
    yield


app = Starlette(routes=routes, lifespan=lifespan)
