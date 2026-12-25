from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config.config import settings
from backend.database.session import engine
from backend.models.base import Base
from backend.models import (
    agent_config,
    analysis,
    application,
    document,
    job,
    profile,
    resume,
    user,
)
from backend.routes import (
    agent,
    ai,
    applications,
    auth,
    automation,
    documents,
    jobs,
    resumes,
    users,
)
from backend.services.scheduler import start_scheduler

Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI Job Application Agent", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/auth", tags=["auth"])
app.include_router(users.router, prefix="/users", tags=["users"])
app.include_router(resumes.router, prefix="/resumes", tags=["resumes"])
app.include_router(ai.router, prefix="/ai", tags=["ai"])
app.include_router(jobs.router, prefix="/jobs", tags=["jobs"])
app.include_router(documents.router, prefix="/documents", tags=["documents"])
app.include_router(applications.router, prefix="/applications", tags=["applications"])
app.include_router(automation.router, prefix="/automation", tags=["automation"])
app.include_router(agent.router, prefix="/agent", tags=["agent"])

start_scheduler()


@app.get("/")
def read_root():
    return {"message": "AI Job Application Agent API"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}
