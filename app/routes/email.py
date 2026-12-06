import json

from starlette.responses import JSONResponse

from app.db import get_db
from app.routes.profile import error
from app.services.cv_parser import ExtractionFailed, LLMUnavailable
from app.services.drafter import write_email
from app.services.matcher import score_person


def _email_json(row):
    return {
        "email_id": row["id"],
        "person_id": row["person_id"],
        "to": row["to_email"],
        "subject": row["subject"],
        "body": row["body"],
        "facts_used": json.loads(row["facts_used"]),
        "status": row["status"],
    }


async def draft_email(request):
    try:
        body = await request.json()
        person_id = int(body["person_id"])
    except Exception:
        return error("bad_input", 'Send JSON like {"person_id": 7}')

    with get_db() as conn:
        prof_row = conn.execute("SELECT * FROM profile WHERE id = 1").fetchone()
        if prof_row is None:
            return error("profile_not_found", "Save a profile first", status=404)

        row = conn.execute(
            """SELECT p.*, c.name AS company_name, c.description, c.sector, c.stage,
                      c.city AS company_city
               FROM person p JOIN company c ON c.id = p.company_id
               WHERE p.id = ?""",
            (person_id,),
        ).fetchone()
        if row is None:
            return error(
                "person_not_found", f"No person with id {person_id}", status=404
            )

        # one draft per person: opening it twice returns the same row
        existing = conn.execute(
            "SELECT * FROM email WHERE profile_id = 1 AND person_id = ?", (person_id,)
        ).fetchone()
        if existing:
            return JSONResponse(_email_json(existing))

    profile = dict(prof_row)
    for f in ("education", "experience", "skills", "interests", "target_roles"):
        profile[f] = json.loads(profile[f])
    person = dict(row)
    for f in ("education", "past_companies", "skills"):
        person[f] = json.loads(person[f])

    _, in_common = score_person(profile, person)

    context = {
        "sender": {
            k: profile[k]
            for k in (
                "name",
                "city",
                "education",
                "experience",
                "skills",
                "interests",
                "target_roles",
            )
        },
        "recipient": {
            "name": person["name"],
            "role": person["role"],
            "education": person["education"],
            "past_companies": person["past_companies"],
        },
        "company": {
            "name": person["company_name"],
            "description": person["description"],
            "sector": person["sector"],
            "stage": person["stage"],
            "city": person["company_city"],
        },
        "in_common": [r["text"] for r in in_common],
    }

    try:
        draft = await write_email(context)
    except LLMUnavailable as e:
        return error("llm_unavailable", str(e), status=503)
    except ExtractionFailed as e:
        return error("draft_failed", str(e), status=502)

    with get_db() as conn:
        cur = conn.execute(
            """INSERT INTO email (profile_id, person_id, to_email, subject, body, facts_used)
               VALUES (1, ?, ?, ?, ?, ?)""",
            (
                person_id,
                person["email"],
                draft["subject"],
                draft["body"],
                json.dumps(in_common),
            ),
        )
        saved = conn.execute(
            "SELECT * FROM email WHERE id = ?", (cur.lastrowid,)
        ).fetchone()

    return JSONResponse(_email_json(saved))


async def update_email(request):
    email_id = request.path_params["id"]
    try:
        body = await request.json()
        subject, text = body["subject"], body["body"]
    except Exception:
        return error("bad_input", 'Send JSON like {"subject": "...", "body": "..."}')
    if not (
        isinstance(subject, str)
        and isinstance(text, str)
        and subject.strip()
        and text.strip()
    ):
        return error("empty_email", "Subject and body can't be empty", status=422)

    with get_db() as conn:
        row = conn.execute(
            "SELECT status FROM email WHERE id = ?", (email_id,)
        ).fetchone()
        if row is None:
            return error("email_not_found", f"No email with id {email_id}", status=404)
        if row["status"] != "draft":
            return error("already_sent", "Only drafts can be edited", status=409)

        conn.execute(
            """UPDATE email SET subject = ?, body = ?, updated_at = datetime('now')
               WHERE id = ?""",
            (subject.strip(), text.strip(), email_id),
        )
        updated = conn.execute(
            "SELECT updated_at FROM email WHERE id = ?", (email_id,)
        ).fetchone()

    return JSONResponse(
        {"email_id": email_id, "status": "draft", "updated_at": updated["updated_at"]}
    )


async def send_email(request):
    email_id = request.path_params["id"]

    with get_db() as conn:
        row = conn.execute(
            "SELECT status FROM email WHERE id = ?", (email_id,)
        ).fetchone()
        if row is None:
            return error("email_not_found", f"No email with id {email_id}", status=404)
        if row["status"] != "draft":
            return error("already_sent", "This email was already sent", status=409)

        # test mode: record the send, deliver nothing
        conn.execute(
            """UPDATE email SET status = 'sent', sent_at = datetime('now'),
                                updated_at = datetime('now')
               WHERE id = ?""",
            (email_id,),
        )
        sent = conn.execute(
            "SELECT sent_at FROM email WHERE id = ?", (email_id,)
        ).fetchone()

    return JSONResponse(
        {
            "email_id": email_id,
            "status": "sent",
            "test_mode": True,
            "sent_at": sent["sent_at"],
            "message": "Saved to outbox. Nothing was delivered (test mode).",
        }
    )
