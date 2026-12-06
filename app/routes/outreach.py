from starlette.responses import JSONResponse

from app.db import get_db
from app.routes.profile import error

STATUSES = ("sent", "replied", "no_response", "meeting_booked")


def _item(r):
    return {
        "email_id": r["id"],
        "person": {"id": r["person_id"], "name": r["person_name"]},
        "company": r["company_name"],
        "subject": r["subject"],
        "sent_at": r["sent_at"],
        "status": r["status"],
        "notes": r["notes"],
    }


async def list_outreach(request):
    status = request.query_params.get("status")
    if status and status not in STATUSES:
        return error("bad_status", f"status must be one of {', '.join(STATUSES)}")

    sql = """SELECT e.id, e.person_id, e.subject, e.sent_at, e.status, e.notes,
                    p.name AS person_name, c.name AS company_name
             FROM email e
             JOIN person p  ON p.id = e.person_id
             JOIN company c ON c.id = p.company_id
             WHERE e.status != 'draft'"""
    args = []
    if status:
        sql += " AND e.status = ?"
        args.append(status)
    sql += " ORDER BY e.sent_at DESC, e.id DESC"

    with get_db() as conn:
        rows = conn.execute(sql, args).fetchall()

    return JSONResponse({"items": [_item(r) for r in rows]})


async def update_outreach(request):
    email_id = request.path_params["id"]
    try:
        body = await request.json()
    except Exception:
        return error("bad_json", "Request body must be valid JSON")
    if not isinstance(body, dict):
        return error("bad_json", "Request body must be a JSON object")

    status, notes = body.get("status"), body.get("notes")
    if status is None and notes is None:
        return error("nothing_to_update", "Send a status, notes, or both")
    if status is not None and status not in STATUSES:
        return error(
            "bad_status", f"status must be one of {', '.join(STATUSES)}", status=422
        )
    if notes is not None:
        if not isinstance(notes, str) or len(notes) > 2000:
            return error(
                "bad_notes", "notes must be text up to 2000 characters", status=422
            )
        notes = notes.strip()

    with get_db() as conn:
        row = conn.execute(
            "SELECT status, notes FROM email WHERE id = ?", (email_id,)
        ).fetchone()
        if row is None:
            return error("email_not_found", f"No email with id {email_id}", status=404)
        if row["status"] == "draft":
            return error("not_sent", "Only sent emails can be tracked", status=409)

        new_status = status if status is not None else row["status"]
        new_notes = notes if notes is not None else row["notes"]
        conn.execute(
            """UPDATE email SET status = ?, notes = ?, updated_at = datetime('now')
               WHERE id = ?""",
            (new_status, new_notes, email_id),
        )
        updated = conn.execute(
            "SELECT updated_at FROM email WHERE id = ?", (email_id,)
        ).fetchone()

    return JSONResponse(
        {
            "email_id": email_id,
            "status": new_status,
            "notes": new_notes,
            "updated_at": updated["updated_at"],
        }
    )
