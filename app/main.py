from contextlib import asynccontextmanager
from pathlib import Path

from starlette.applications import Starlette
from starlette.responses import JSONResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles
from starlette.templating import Jinja2Templates

from app.db import init_db
from app.routes.email import draft_email, send_email, update_email
from app.routes.matches import get_matches, run_matches
from app.routes.outreach import list_outreach, update_outreach
from app.routes.people import get_person
from app.routes.profile import extract, get_profile, save_profile

BASE = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=BASE / "templates")


async def health(request):
    return JSONResponse({"status": "ok"})


def page(name):
    async def handler(request):
        return templates.TemplateResponse(
            request, name, {"id": request.path_params.get("id")}
        )
    return handler


routes = [
    Route("/health", health),
    # pages
    Route("/", page("index.html")),
    Route("/matches", page("matches.html")),
    Route("/person/{id:int}", page("person.html")),
    Route("/email/{id:int}", page("email.html")),
    Route("/tracker", page("tracker.html")),
    # api
    Route("/api/profile/extract", extract, methods=["POST"]),
    Route("/api/profile", save_profile, methods=["POST"]),
    Route("/api/profile", get_profile, methods=["GET"]),
    Route("/api/matches/run", run_matches, methods=["POST"]),
    Route("/api/matches", get_matches, methods=["GET"]),
    Route("/api/people/{id:int}", get_person, methods=["GET"]),
    Route("/api/emails/draft", draft_email, methods=["POST"]),
    Route("/api/emails/{id:int}", update_email, methods=["PUT"]),
    Route("/api/emails/{id:int}/send", send_email, methods=["POST"]),
    Route("/api/outreach", list_outreach, methods=["GET"]),
    Route("/api/outreach/{id:int}", update_outreach, methods=["PATCH"]),
    Mount("/static", StaticFiles(directory=BASE / "static"), name="static"),
]


@asynccontextmanager
async def lifespan(app):
    init_db()
    yield


app = Starlette(routes=routes, lifespan=lifespan)