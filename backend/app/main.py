from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.auth import init_gee
from app.core.config import settings
from app.api.routes import chat, report, trace

app = FastAPI(title="Flood Risk Agent")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup():
    init_gee()

# Routes
app.include_router(chat.router, prefix="/api/v1")
app.include_router(report.router, prefix="/api/v1")
app.include_router(trace.router, prefix="/api/v1")

@app.get("/health")
def health():
    return {"status": "ok"}