from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.database import Base, engine
from app.models import User, Dataset
from app.api import (
    auth,
    datasets,
    cleaning,
    analytics,
    ai,
    dashboard,
    exports,
    visualizations,
)

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Business Intelligence Copilot",
    description="AI-powered data analytics and business intelligence platform",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

prefix = "/api/v1"
app.include_router(auth.router, prefix=f"{prefix}/auth", tags=["Authentication"])
app.include_router(datasets.router, prefix=f"{prefix}/datasets", tags=["Datasets"])
app.include_router(cleaning.router, prefix=f"{prefix}/cleaning", tags=["Data Cleaning"])
app.include_router(analytics.router, prefix=f"{prefix}/analytics", tags=["Analytics"])
app.include_router(ai.router, prefix=f"{prefix}/ai", tags=["AI Intelligence"])
app.include_router(dashboard.router, prefix=f"{prefix}/dashboard", tags=["Dashboard"])
app.include_router(exports.router, prefix=f"{prefix}/exports", tags=["Exports"])
app.include_router(
    visualizations.router,
    prefix=f"{prefix}/visualizations",
    tags=["Data Visualization"],
)


@app.get("/")
def root():
    return {
        "message": "Business Intelligence Copilot API is running",
        "docs": "/docs",
    }


@app.get("/health")
def health():
    return {"status": "healthy"}
