# Startup Outreach

A cold-emailing tool for people who want to work at startups in India. You add your background, the tool ranks founders by what you have in common, and it drafts a personalised email for each one. You review and edit the email, "send" it in test mode, and track what happened next.

Built for the Proofr Founding Full-Stack Tech Internship assignment.

> **Test mode only.** Nothing is ever emailed. "Send" records the email in the database and marks it as sent. See [Limitations](#limitations).
>
> **The startup data is synthetic.** The companies and founders are generated fakes (the `source` column says `synthetic` on every row), so no real person's details are in this repo.

## The flow

```
Profile  ->  Matches  ->  Person  ->  Email  ->  Tracker
 upload       ranked       detail      draft,      status and
 CV or        list with    view        edit,       notes
 form         reasons                  test-send
```

1. **Profile.** Upload a CV (PDF) to pre-fill the form, or type the details in. Fix anything wrong, add your interests and target roles, and save.
2. **Matches.** Every founder is scored against your profile. Each result lists the reasons it matched.
3. **Person.** Their background, their company, and what you have in common with them.
4. **Email.** A draft written from your profile and the shared facts. Edit it, then send in test mode.
5. **Tracker.** Sent emails with a status (`sent`, `replied`, `no_response`, `meeting_booked`) and notes, both editable.

## Stack

| Part | Choice |
|---|---|
| Backend | Python 3.12, [Starlette](https://www.starlette.io/) served by uvicorn |
| Database | SQLite (standard library `sqlite3`) |
| Pages | Jinja2 templates, vanilla JavaScript (`fetch`), [Pico.css](https://picocss.com/) from a CDN |
| CV parsing | [LiteParse](https://developers.llamaindex.ai/liteparse/), local and key-free |
| CV extraction and email drafting | A free model on [OpenRouter](https://openrouter.ai/) |
| HTTP client | `httpx2` |

## Setup

You need Python 3.12 or newer.

```bash
git clone https://github.com/girdharshukla-dev/proofr-assignment.git
cd proofr-assignment

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python scripts/generate_data.py    # writes the fake startups into data/
python scripts/seed_db.py          # builds data/app.db from them

uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000>.

The `data/` folder is gitignored, so the two scripts above create everything in it. Re-running `seed_db.py` resets the companies and people, and it also deletes any matches and emails tied to them.

### Optional: enable the AI features

CV extraction and email drafting call a free model through OpenRouter, which needs an API key. Copy `.env.example` to `.env`, fill it in, and load it before starting the server:

```dotenv
OPENROUTER_API_KEY=your-key-here
OPENROUTER_MODEL=nvidia/nemotron-3.5-super-vl:free
```

```bash
set -a; source .env; set +a
uvicorn app.main:app --reload
```

The app reads plain environment variables and has no `.env` loader. The key is never committed, and `.env` is in `.gitignore`.

**Without a key,** the app still starts. You can fill in the profile form by hand, run matching and open the person pages. "Extract from CV" and "Draft email" return an `llm_unavailable` error, and because test-send and the tracker need a draft, they can't be used either.

**Privacy note:** with a key set, CV text and email context are sent to the model provider. Free endpoints may retain and train on inputs, so use a CV you are comfortable sharing.

## How matching works

Each founder is scored against your profile using four signals:

| Signal | Points | Example reason |
|---|---|---|
| Shared college | 40 | "Both studied at IIT Bombay" |
| Shared past company | 30 | "Both worked at Brightwave" |
| Company sector is in your interests | 20 | "Works in fintech, which is in your interests" |
| Company is in your city | 10 | "Based in Bengaluru, like you" |

The score is the total divided by 100. Founders with no matching signal are left out, and the rest are sorted by score. The same scoring function powers the list and the person page, so the two never disagree.

Matching is case-insensitive and exact. "IIT Kanpur" will not match "Indian Institute of Technology Kanpur".

## How emails are written

The model receives your profile, the founder, their company, and the list of things you have in common. It is told to write a short email in your voice and to use only the information it was given. The draft is stored with the shared facts, so the review screen can show what it was built from.

Every email is reviewed and edited by the user before it can be sent.

## Project layout

```
app/
  main.py            routes and app setup
  db.py              SQLite connection and schema setup
  schema.sql         tables: profile, company, person, match, email
  routes/            profile, matches, people, emails, outreach
  services/          cv_parser.py, matcher.py, drafter.py
  templates/         base, index, matches, person, email, tracker
  static/app.js      small fetch helpers shared by the pages
scripts/
  generate_data.py   writes synthetic companies and founders to data/
  seed_db.py         loads those CSVs into SQLite
```

## API

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/profile/extract` | Parse an uploaded CV into profile fields (saves nothing) |
| POST | `/api/profile` | Save the confirmed profile |
| GET | `/api/profile` | Read the saved profile |
| POST | `/api/matches/run` | Score everyone against the profile and store the results |
| GET | `/api/matches` | Read the stored ranking |
| GET | `/api/people/{id}` | One person, their company, and what you share |
| POST | `/api/emails/draft` | Create (or return) the draft for a person |
| PUT | `/api/emails/{id}` | Save edits to a draft |
| POST | `/api/emails/{id}/send` | Test-mode send |
| GET | `/api/outreach` | List sent emails (`?status=` filter) |
| PATCH | `/api/outreach/{id}` | Update a sent email's status or notes |

Errors always look like `{"error": "code", "detail": "message"}`.

## Limitations

- **No real delivery.** Send only updates a row. Going live would mean replacing that one step with an SMTP provider or email API, plus SPF/DKIM setup and bounce handling.
- **Single user, no login.** There is one profile, so people sharing a hosted copy would overwrite each other.
- **Synthetic data.** Real startups and a founder-email approach (pattern generation plus an MX check) are not built into this version.
- **No-key mode is limited.** Drafting needs the model, and there is no template fallback yet.
- **CV extraction is imperfect.** Multi-column CVs can come out of the parser with fields in the wrong order, which is why the extracted fields are always shown for the user to correct before anything is saved.
- **Exact-match matching.** No aliases or fuzzy matching for college and company names.
- **Statuses are set by hand.** The app cannot see real replies.
