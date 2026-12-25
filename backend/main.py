from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config.config import settings
from backend.database.session import engine
from backend.models.base import Base
from backend.models import application, job, user

Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI Job Application Agent", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def read_root():
    return {"message": "AI Job Application Agent API"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}
