# AI Job Application Agent

An AI-powered job application automation platform: search for jobs, analyze job descriptions against your resume with ATS scoring, generate tailored ATS-friendly resumes and cover letters, automate application forms, and track every application from a dashboard.

## Tech Stack

- **Backend:** Python, FastAPI, SQLAlchemy, PostgreSQL
- **Frontend:** React, Tailwind CSS
- **AI:** Mistral AI API, local LLMs via Ollama
- **Automation:** Playwright (Selenium as optional alternative)
- **Scheduling:** APScheduler

## Project Structure

```
├── frontend/                 # React + Tailwind dashboard
├── backend/
│   ├── agents/               # Job search & analysis agents
│   ├── automation/           # Playwright application agent
│   ├── services/             # Business logic (AI, email, etc.)
│   ├── models/               # SQLAlchemy models
│   ├── routes/               # API endpoints
│   ├── utils/                # Helpers (security, files)
│   ├── database/             # DB engine & session
│   ├── config/               # Settings
│   ├── main.py
│   └── requirements.txt
├── uploads/                  # Original resumes (gitignored)
├── generated_resumes/        # AI-customized resumes (gitignored)
├── generated_cover_letters/  # Generated cover letters (gitignored)
└── tests/
```

## Phase 1 — Setup

1. Create a PostgreSQL database named `jobagent`.
2. Copy `.env.example` to `.env` and fill in your values.
3. Install dependencies:

   ```bash
   pip install -r backend/requirements.txt
   ```

4. Run the API from the repository root:

   ```bash
   uvicorn backend.main:app --reload
   ```

5. Open http://localhost:8000/docs for the interactive API docs and http://localhost:8000/health for the health check.

The database tables (`users`, `jobs`, `applications`) are created automatically on startup.

## Frontend (React dashboard)

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The dashboard expects the API at http://localhost:8000;
override with the `VITE_API_URL` environment variable. Create a production build with
`npm run build`.

## Roadmap

1. Project setup and database
2. Authentication (JWT) and user profile
3. Resume upload and parsing (PDF/DOCX)
4. Mistral AI resume analysis and ATS scoring
5. Job search integration
6. ATS matching system
7. Resume and cover letter generation (PDF/DOCX)
8. Playwright application automation
9. Application tracking dashboard (React)
10. Scheduler and email notifications
11. Testing and deployment
