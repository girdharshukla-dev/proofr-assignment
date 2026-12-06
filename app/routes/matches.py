import json

from starlette.responses import JSONResponse

from app.db import get_db
from app.routes.profile import error
from app.services.matcher import rank


def _limit(value, default=20):
    try:
        return max(1, min(int(value), 100))
    except (TypeError, ValueError):
        return default


def _read_matches(conn, limit):
    rows = conn.execute(
        """SELECT m.person_id, m.score, m.reasons, m.reason_summary,
                  p.name, p.role,
                  c.id AS company_id, c.name AS company_name,
                  c.sector, c.stage, c.city
           FROM match m
           JOIN person p  ON p.id = m.person_id
           JOIN company c ON c.id = p.company_id
           WHERE m.profile_id = 1
           ORDER BY m.score DESC, c.name
           LIMIT ?""",
        (limit,),
    ).fetchall()
    return [
        {
            "person_id": r["person_id"],
            "name": r["name"],
            "role": r["role"],
            "company": {
                "id": r["company_id"],
                "name": r["company_name"],
                "sector": r["sector"],
                "stage": r["stage"],
                "city": r["city"],
            },
            "score": r["score"],
            "reasons": json.loads(r["reasons"]),
            "reason_summary": r["reason_summary"],
        }
        for r in rows
    ]


async def run_matches(request):
    try:
        body = await request.json()
    except Exception:
        body = {}
    limit = _limit(body.get("limit") if isinstance(body, dict) else None)

    with get_db() as conn:
        row = conn.execute("SELECT * FROM profile WHERE id = 1").fetchone()
        if row is None:
            return error(
                "profile_not_found", "Save a profile before running matches", status=404
            )
        profile = dict(row)
        for f in ("education", "experience", "interests"):
            profile[f] = json.loads(profile[f])

        people = []
        for r in conn.execute(
            """SELECT p.id, p.education, p.past_companies,
                      c.name AS company_name, c.sector, c.city AS company_city
               FROM person p JOIN company c ON c.id = p.company_id"""
        ):
            p = dict(r)
            p["education"] = json.loads(p["education"])
            p["past_companies"] = json.loads(p["past_companies"])
            people.append(p)

        ranked = rank(profile, people, limit=10_000)  # store everyone who matched

        conn.execute("DELETE FROM match WHERE profile_id = 1")
        conn.executemany(
            """INSERT INTO match (profile_id, person_id, score, reasons, reason_summary)
               VALUES (1, ?, ?, ?, ?)""",
            [
                (
                    m["person_id"],
                    m["score"],
                    json.dumps(m["reasons"]),
                    m["reason_summary"],
                )
                for m in ranked
            ],
        )
        matches = _read_matches(conn, limit)

    return JSONResponse({"profile_id": 1, "count": len(matches), "matches": matches})


async def get_matches(request):
    limit = _limit(request.query_params.get("limit"))
    with get_db() as conn:
        matches = _read_matches(conn, limit)
    return JSONResponse({"profile_id": 1, "count": len(matches), "matches": matches})
