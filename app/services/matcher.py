WEIGHTS = {"college": 40, "past_company": 30, "interest": 20, "city": 10}


def _name(x):
    """Education entries can be plain strings (people) or dicts (profile)."""
    if isinstance(x, dict):
        x = x.get("institution") or x.get("company") or ""
    return x.strip().lower() if isinstance(x, str) else ""


def _names(items):
    return {n for n in (_name(i) for i in items or []) if n}


def score_person(profile, person):
    """Return (score between 0 and 1, list of {type, text} reasons)."""
    reasons, points = [], 0

    my_colleges = _names(profile.get("education"))
    for college in person.get("education") or []:
        if _name(college) in my_colleges:
            reasons.append({"type": "college", "text": f"Both studied at {college}"})
            points += WEIGHTS["college"]
            break

    my_companies = _names(profile.get("experience"))
    for company in person.get("past_companies") or []:
        if _name(company) in my_companies:
            reasons.append(
                {"type": "past_company", "text": f"Both worked at {company}"}
            )
            points += WEIGHTS["past_company"]
            break

    sector = (person.get("sector") or "").strip().lower()
    my_interests = {i.strip().lower() for i in profile.get("interests") or []}
    if sector and sector in my_interests:
        reasons.append(
            {
                "type": "interest",
                "text": f"{person.get('company_name')} works in {sector}, which is in your interests",
            }
        )
        points += WEIGHTS["interest"]

    city = (person.get("company_city") or "").strip()
    if city and city.lower() == (profile.get("city") or "").strip().lower():
        reasons.append({"type": "city", "text": f"Based in {city}, like you"})
        points += WEIGHTS["city"]

    return points / sum(WEIGHTS.values()), reasons


def rank(profile, people, limit=20):
    results = []
    for person in people:
        score, reasons = score_person(profile, person)
        if not reasons:
            continue  # no shared signal, so not a match
        results.append(
            {
                "person_id": person["id"],
                "score": round(score, 2),
                "reasons": reasons,
                "reason_summary": "; ".join(r["text"] for r in reasons[:2]),
                "_company": person.get("company_name") or "",
            }
        )
    results.sort(key=lambda r: (-r["score"], r["_company"]))
    for r in results:
        del r["_company"]
    return results[:limit]


if __name__ == "__main__":
    profile = {
        "city": "Bengaluru",
        "education": [{"institution": "IIT Bombay"}],
        "experience": [{"company": "Brightwave"}],
        "interests": ["fintech"],
    }
    people = [
        {
            "id": 1,
            "education": ["IIT Bombay"],
            "past_companies": ["Brightwave"],
            "company_name": "Novaly",
            "sector": "fintech",
            "company_city": "Bengaluru",
        },
        {
            "id": 2,
            "education": ["DTU"],
            "past_companies": [],
            "company_name": "Zenloop",
            "sector": "fintech",
            "company_city": "Pune",
        },
        {
            "id": 3,
            "education": ["DTU"],
            "past_companies": [],
            "company_name": "Quillstack",
            "sector": "climate",
            "company_city": "Pune",
        },
    ]
    for r in rank(profile, people):
        print(r)
