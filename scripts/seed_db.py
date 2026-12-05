import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))  # so `from app.db import ...` works

from app.db import get_db, init_db

DATA = ROOT / "data"


def to_list(cell):
    """'IIT Kanpur;BITS Pilani' -> '["IIT Kanpur", "BITS Pilani"]'"""
    items = [x.strip() for x in (cell or "").split(";") if x.strip()]
    return json.dumps(items)


def read_csv(name):
    with open(DATA / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def seed():
    init_db()
    companies = read_csv("companies.csv")
    people = read_csv("people.csv")

    with get_db() as conn:
        # clean slate, so re-running never duplicates
        conn.execute("DELETE FROM person")
        conn.execute("DELETE FROM company")

        for c in companies:
            conn.execute(
                """INSERT INTO company
                   (name, description, sector, stage, city, website, domain,
                    founded_year, source, why_included)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    c["name"],
                    c["description"],
                    c["sector"],
                    c["stage"],
                    c["city"],
                    c["website"],
                    c["domain"],
                    int(c["founded_year"]),
                    c["source"],
                    c["why_included"],
                ),
            )

        # name -> id, so the CSV never needs ids
        ids = {r["name"]: r["id"] for r in conn.execute("SELECT id, name FROM company")}

        for p in people:
            conn.execute(
                """INSERT INTO person
                   (company_id, name, role, education, past_companies, skills,
                    linkedin_url, email, source)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    ids[p["company_name"]],
                    p["name"],
                    p["role"],
                    to_list(p["education"]),
                    to_list(p["past_companies"]),
                    to_list(p["skills"]),
                    p["linkedin_url"] or None,
                    p["email"] or None,
                    p["source"],
                ),
            )

    print(f"Seeded {len(companies)} companies, {len(people)} people")


if __name__ == "__main__":
    seed()
