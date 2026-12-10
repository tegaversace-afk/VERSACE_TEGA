from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.auth import router as auth_router
from app.api.kyc import router as kyc_router
from app.api.admin import router as admin_router
from app.api.wallets import router as wallets_router
from app.api.beneficiaries import router as beneficiaries_router
from app.api.split_rules import router as split_rules_router
from app.api.split_preview import router as split_preview_router


app = FastAPI(
    title="PaySplit API",
    description="Salary splitting and financial management platform",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(kyc_router)
app.include_router(admin_router)
app.include_router(wallets_router)
app.include_router(beneficiaries_router)
app.include_router(split_rules_router)
app.include_router(split_preview_router)


@app.get("/")
def root():
    return {
        "message": "Welcome to PaySplit API",
        "status": "running",
    }


@app.get("/health")
def health_check():
    return {"status": "healthy"}