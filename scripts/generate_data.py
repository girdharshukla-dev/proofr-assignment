import csv
import random
from pathlib import Path

random.seed(42)
OUT = Path(__file__).resolve().parent.parent / "data"

CITIES = ["Bengaluru", "Mumbai", "Delhi NCR", "Hyderabad", "Pune", "Chennai"]
SECTORS = [
    "fintech",
    "edtech",
    "healthtech",
    "saas",
    "consumer",
    "ai",
    "logistics",
    "climate",
]
STAGES = ["pre-seed", "seed", "series A", "series B"]
COLLEGES = [
    "IIT Kanpur",
    "IIT Bombay",
    "IIT Delhi",
    "BITS Pilani",
    "NIT Trichy",
    "IIIT Hyderabad",
    "VIT",
    "DTU",
]

PREFIX = [
    "Zen",
    "Nova",
    "Kiro",
    "Bolt",
    "Aura",
    "Veda",
    "Pixel",
    "Orbit",
    "Lumo",
    "Terra",
    "Flux",
    "Quill",
]
SUFFIX = [
    "lytic",
    "loop",
    "stack",
    "ly",
    "base",
    "ify",
    "works",
    "grid",
    "mint",
    "pilot",
]
TAIL = ["Labs", "Technologies", "AI", "Systems", ""]

FIRST = [
    "Aarav",
    "Diya",
    "Rohan",
    "Ananya",
    "Kabir",
    "Meera",
    "Vihaan",
    "Isha",
    "Arjun",
    "Saanvi",
    "Reyansh",
    "Tara",
]
LAST = [
    "Mehta",
    "Iyer",
    "Kapoor",
    "Nair",
    "Reddy",
    "Sinha",
    "Bose",
    "Menon",
    "Chopra",
    "Rao",
    "Joshi",
    "Khanna",
]
ROLES = ["Co-founder & CEO", "Co-founder & CTO", "Founder", "Co-founder & COO"]

# Fictional past employers, so no real company is attached to a fake person
PAST = [
    "Brightwave",
    "Cobalt Systems",
    "Marigold Pay",
    "Northstar Tech",
    "Gridline",
    "Sparrow Labs",
    "Helix Retail",
    "Pinecone Works",
]


def make_companies(n):
    names, rows = set(), []
    while len(rows) < n:
        name = (
            random.choice(PREFIX) + random.choice(SUFFIX) + " " + random.choice(TAIL)
        ).strip()
        if name in names:
            continue
        names.add(name)
        sector = random.choice(SECTORS)
        slug = name.lower().replace(" ", "")
        rows.append(
            {
                "name": name,
                "description": f"Synthetic {sector} startup used for development.",
                "sector": sector,
                "stage": random.choice(STAGES),
                "city": random.choice(CITIES),
                "website": f"https://{slug}.example.com",
                "domain": f"{slug}.example.com",
                "founded_year": random.randint(2018, 2025),
                "source": "synthetic",
                "why_included": f"Placeholder reason: interesting {sector} problem.",
            }
        )
    return rows


def make_people(companies):
    rows = []
    for c in companies:
        for _ in range(random.choice([1, 1, 2])):
            rows.append(
                {
                    "company_name": c["name"],
                    "name": f"{random.choice(FIRST)} {random.choice(LAST)}",
                    "role": random.choice(ROLES),
                    "education": random.choice(COLLEGES),
                    "past_companies": ";".join(
                        random.sample(PAST, random.randint(0, 2))
                    ),
                    "skills": "",
                    "linkedin_url": "",
                    "email": "",
                    "source": "synthetic",
                }
            )
    return rows


def write(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    companies = make_companies(40)
    people = make_people(companies)
    write(OUT / "companies.csv", companies)
    write(OUT / "people.csv", people)
    print(f"Wrote {len(companies)} companies, {len(people)} people to {OUT}")
