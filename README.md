# SkillBridge — AI-Powered Career Intelligence Platform

**Tagline:** *Bridge the Gap. Build Your Future.*

SkillBridge analyzes a student's or job seeker's current skills against industry career benchmarks, computes a deterministic weighted readiness score, surfaces missing technical and soft skills, and generates a trackable 3-tier learning roadmap.

## Live Links

- **Live Web App (Vercel):** https://skillbridge-ai-red-xi.vercel.app
- **Alternate Vercel URL:** https://skillbridge-ai-anushka-singh6.vercel.app
- **Backend REST API (Render):** https://skillbridge-api-nb5g.onrender.com ([Health Check](https://skillbridge-api-nb5g.onrender.com/api/health))
- **GitHub Repository:** https://github.com/anushka05-codes/Skill-Bridge

> **Note:** The Render backend runs on Render's Free tier, so the first API request after a period of inactivity may take ~20–30 seconds while the server wakes up.

---

## Key Features

- **AI Skill Gap Analyzer:** Compares your skills and proficiency levels (`Beginner`, `Intermediate`, `Advanced`) against role benchmarks using a weighted Pandas matrix (`gap_engine.py`), normalizing common aliases (e.g., `postgres` → `SQL`, `powerbi` → `Power BI`, `js` → `JavaScript`).
- **Job Description & Resume Skill Extractor:** Uses BeautifulSoup (`scraper_utils.py`) to parse pasted plain text or HTML snippets and detect normalized skills automatically.
- **Personalized 3-Tier Learning Roadmap:** Breaks missing and improvable skills into `Beginner`, `Intermediate`, and `Advanced` milestones with search, tier, and completion filters.
- **Career Intelligence Index (7 Seeded Tracks):** Explore required skills, responsibilities, career stages, and beginner paths for:
  - Data Analyst
  - Business Analyst
  - Data Scientist
  - Software Developer
  - UI/UX Designer
  - Cybersecurity Analyst
  - AI/ML Engineer
- **Student Dashboard & Auth:** Interactive Chart.js visualizations, saved analysis history, activity log, profile settings, standard email/password registration, and one-click Demo Student access (`demo@skillbridge.ai`).

---

## Tech Stack

- **Frontend:** HTML5, CSS3, Vanilla JavaScript, Chart.js 4, HTML5 Canvas animations (hosted on **Vercel**)
- **Backend:** Python 3.12, Flask, Flask-CORS, Gunicorn, `itsdangerous` Bearer token + session auth (hosted on **Render**)
- **Data & Parsing:** Pandas (weighted gap engine), BeautifulSoup4 (HTML/text skill extraction), SQLite (`skillbridge.db`)

---

## Project Structure

```text
skillbridge/
├── frontend/                  # Static frontend deployed to Vercel (and served locally by Flask)
│   ├── index.html             # Multi-view SPA (Home, Dashboard, Analyzer, Roadmap, Careers, Profile)
│   ├── css/styles.css         # Dark-tech SaaS theme & responsive layout
│   └── js/
│       ├── config.js          # Runtime API URL config (local relative /api vs Render URL)
│       └── app.js             # UI state, API client, Chart.js charts & canvas animations
├── tests/
│   └── test_app.py            # Unittest suite covering auth, CORS, gap engine, JD parser & routes
├── app.py                     # Flask REST API, CORS & Bearer/session auth
├── database.py                # SQLite schema & 7 seeded career tracks + demo student
├── gap_engine.py              # Pandas weighted skill-gap analysis & roadmap prioritization
├── scraper_utils.py           # BeautifulSoup job-description skill extractor
├── render.yaml                # Render Blueprint configuration
├── vercel.json                # Vercel static output configuration (outputDirectory -> frontend)
└── requirements.txt           # Python dependencies
```

---

## REST API Endpoints

| Method | Endpoint | Auth | Description |
| --- | --- | --- | --- |
| `GET` | `/api/health` | Public | Service health check |
| `GET` | `/api/roles` | Public | List/search seeded career roles (`?q=`, `?category=`) |
| `GET` | `/api/roles/<slug>` | Public | Fetch single career role details |
| `POST` | `/api/auth/register` | Public | Create user account & return Bearer token |
| `POST` | `/api/auth/login` | Public | Sign in with credentials or `{"demo": true}` |
| `POST` | `/api/auth/logout` | Public | Clear active session |
| `GET` | `/api/auth/me` | Optional | Return current authenticated user payload |
| `PUT` | `/api/profile` | Required | Update profile details, career goal & skill inventory |
| `POST` | `/api/analyze` | Optional | Run weighted skill-gap analysis (saves when logged in) |
| `POST` | `/api/extract-jd` | Public | Extract normalized skills from HTML or plain text |
| `GET` | `/api/dashboard` | Required | Fetch dashboard metrics, history & activity feed |
| `POST` | `/api/roadmap/toggle` | Required | Mark a roadmap milestone completed or pending |

---

## Running Locally

```powershell
git clone https://github.com/anushka05-codes/Skill-Bridge.git
cd Skill-Bridge
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000`. In local development (`localhost` / `127.0.0.1`), `frontend/js/config.js` automatically routes API calls to same-origin `/api/...`.

### Running Tests

```powershell
python -m unittest discover -s tests -v
```

---

## Deployment Setup (Vercel + Render)

SkillBridge uses a split deployment architecture:

1. **Backend API on Render (`render.yaml`)**
   - **Runtime:** Python 3 (`PYTHON_VERSION=3.12.8`)
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app --bind 0.0.0.0:$PORT --workers 2 --threads 4 --timeout 60`
   - **Health Check Path:** `/api/health`
   - **Environment Variables:**
     - `SKILLBRIDGE_SECRET_KEY`: strong random secret for Flask sessions & Bearer tokens
     - `CORS_ORIGINS`: `https://skillbridge-ai-red-xi.vercel.app,https://skillbridge-ai-anushka-singh6.vercel.app`
     - *(Optional)* `SKILLBRIDGE_DB_PATH`: custom path if using a Render Persistent Disk
2. **Frontend on Vercel (`vercel.json`)**
   - Configured with `"outputDirectory": "frontend"` and `"cleanUrls": true` (no build step required).
   - `frontend/js/config.js` points production traffic to `https://skillbridge-api-nb5g.onrender.com` (and supports temporary overrides via `?api=https://your-api-url`).
