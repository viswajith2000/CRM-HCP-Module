"""FastAPI entry point for the AI-first CRM — HCP Log Interaction module."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import Base, engine
from .routers import hcps, interactions, chat
from .seed import seed_if_empty

app = FastAPI(
    title="AI-First CRM — HCP Module",
    description="Log Interaction Screen backend: FastAPI + LangGraph + Groq + PostgreSQL",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(hcps.router)
app.include_router(interactions.router)
app.include_router(chat.router)


@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)
    seed_if_empty()


@app.get("/api/health")
def health():
    return {"status": "ok"}
