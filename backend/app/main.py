from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config.settings import settings
from app.routers import (
    analytics,
    chatbot,
    compliance,
    dashboard,
    documents,
    recommendations,
    upload,
)

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Industrial Brain AI Backend",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(dashboard.router)
app.include_router(analytics.router)
app.include_router(compliance.router)
app.include_router(recommendations.router)
app.include_router(upload.router)
app.include_router(documents.router)
app.include_router(chatbot.router)


@app.get("/")
def home():
    return {
        "status": "success",
        "message": "Industrial Brain AI Backend Running",
        "version": "1.0.0",
    }


@app.get("/health")
def health():
    return {"status": "healthy"}