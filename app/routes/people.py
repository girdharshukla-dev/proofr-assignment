import json

from starlette.responses import JSONResponse

from app.db import get_db
from app.routes.profile import error
from app.services.matcher import score_person


async def get_person(request):
    person_id = request.path_params["id"]

    with get_db() as conn:
        row = conn.execute(
            """SELECT p.*, c.name AS company_name, c.description, c.sector, c.stage,
                      c.city AS company_city, c.website, c.founded_year,
                      c.source AS company_source, c.why_included
               FROM person p JOIN company c ON c.id = p.company_id
               WHERE p.id = ?""",
            (person_id,),
        ).fetchone()
        if row is None:
            return error(
                "person_not_found", f"No person with id {person_id}", status=404
            )

        prof_row = conn.execute("SELECT * FROM profile WHERE id = 1").fetchone()

    person = dict(row)
    for f in ("education", "past_companies", "skills"):
        person[f] = json.loads(person[f])

    # same scoring function as the ranking, so the list and this page always agree
    in_common, score = [], None
    if prof_row is not None:
        profile = dict(prof_row)
        for f in ("education", "experience", "interests"):
            profile[f] = json.loads(profile[f])
        score, in_common = score_person(profile, person)
        score = round(score, 2)

    return JSONResponse(
        {
            "id": person["id"],
            "name": person["name"],
            "role": person["role"],
            "education": person["education"],
            "past_companies": person["past_companies"],
            "skills": person["skills"],
            "linkedin_url": person["linkedin_url"],
            "email_status": person["email_status"],
            "source": person["source"],
            "company": {
                "id": person["company_id"],
                "name": person["company_name"],
                "description": person["description"],
                "sector": person["sector"],
                "stage": person["stage"],
                "city": person["company_city"],
                "website": person["website"],
                "founded_year": person["founded_year"],
                "source": person["company_source"],
                "why_included": person["why_included"],
            },
            "score": score,
            "in_common": in_common,
        }
    )
