import os

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import mto

load_dotenv()

app = FastAPI(
    title="Isometric MTO Generator",
    description="Upload a piping isometric drawing and extract a structured Material Take-Off (MTO).",
)
app.state.job_store = {}

allowed_origins = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in allowed_origins],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(mto.router, prefix="/api")


@app.get("/api/health")
def health() -> dict[str, bool | str]:
    mock_mode = not bool(os.getenv("GEMINI_API_KEY")) and not bool(os.getenv("OPENAI_API_KEY"))
    return {"status": "ok", "mock_mode": mock_mode}
