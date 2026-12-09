from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.database import Base, engine
from backend.app import models
from backend.app.routes import drivers, requests


app = FastAPI(
    title="RouteEarner API",
    description="Backend API for the RouteEarner ride-hailing and delivery platform.",
    version="1.0.0"
)


origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]


app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def create_tables():
    Base.metadata.create_all(bind=engine)


app.include_router(drivers.router)
app.include_router(requests.router)


@app.get("/")
def home():
    return {
        "message": "Welcome to RouteEarner API",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "application": "RouteEarner"
    }