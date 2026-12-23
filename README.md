# AI Disaster Response Assistant

A web app for floods, earthquakes, cyclones, landslides and fires. People report what they see, find open shelters and get safety steps. Officers handle the reports and send alerts.

> A learning project, not an emergency service. In danger, call your local emergency number (112 in India).

## What each role can do

| Role | Can |
| --- | --- |
| Anyone | See alerts, all shelters and the nearest ones with space |
| Citizen | Report disasters, follow their own reports, ask the safety assistant |
| Officer | See all reports, accept them and move them to resolved, send alerts |
| Admin | All of the above, plus manage shelters and user roles |

## Design choices

- **Sign-up only creates citizens.** Roles are changed by an admin, and the first admin comes from environment variables.
- **Reports move one step at a time:** reported, accepted, in progress, resolved. A row lock stops two officers accepting the same report.
- **The assistant works without an LLM.** It has fixed advice for each disaster type. With an OpenAI key, a model words the answer from that advice. If the call fails, the fixed advice is shown.
- **The emergency number always comes first** in an answer, and is added by code.

## Run it

**With Docker** (app and PostgreSQL): copy `.env.example` to `.env`, fill it in, then:

```bash
docker compose up --build
```

Open http://localhost:8000. The API docs are at `/docs`.

**For development** (uses SQLite; needs Python 3.12+ and Node 22+):

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

Set `ADMIN_EMAIL` and `ADMIN_PASSWORD` before starting to get an admin account.

```bash
cd frontend
npm install
npm run dev
```

Run the tests with `pytest` in `backend`.

## Docs

[API](docs/API.md) · [Database](docs/Database.md) · [Features](docs/features.md) · [Original project plan](docs/project_plan.md)

## Not built yet

- Photo upload and image analysis
- A map inside the app (shelters link to OpenStreetMap)
- Push or SMS alerts; users see new alerts when the page loads
- A login rate limit, which is needed before hosting it publicly

## Stack

React, TypeScript, Vite, Python, FastAPI, SQLAlchemy, PostgreSQL, OpenAI API, Docker
