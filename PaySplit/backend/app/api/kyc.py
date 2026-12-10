from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, KYCRecord
from app.api.auth import get_verified_user
from app.schemas.kyc import KYCSubmitRequest, KYCResponse


router = APIRouter(prefix="/kyc", tags=["KYC"])


def mask_identifier(value: str) -> str:
    return "*" * 7 + value[-4:]


@router.post("/submit", response_model=KYCResponse)
def submit_kyc(
    data: KYCSubmitRequest,
    current_user: User = Depends(get_verified_user),
    db: Session = Depends(get_db),
):
    existing_record = db.query(KYCRecord).filter(
        KYCRecord.user_id == current_user.id
    ).first()

    if existing_record:
        raise HTTPException(
            status_code=400,
            detail="KYC submission already exists",
        )

    record = KYCRecord(
        user_id=current_user.id,
        identity_type=data.identity_type,
        masked_identifier=mask_identifier(data.identity_number),
        provider="pending_provider_integration",
        status="pending",
        submitted_at=datetime.now(timezone.utc),
    )

    db.add(record)
    current_user.kyc_status = "pending"
    db.commit()

    return {
        "kyc_status": "pending",
        "identity_type": data.identity_type,
        "masked_identifier": record.masked_identifier,
        "provider": record.provider,
        "message": "KYC submission received. Provider verification is not yet connected.",
    }


@router.get("/status", response_model=KYCResponse)
def get_kyc_status(
    current_user: User = Depends(get_verified_user),
    db: Session = Depends(get_db),
):
    record = db.query(KYCRecord).filter(
        KYCRecord.user_id == current_user.id
    ).first()

    if not record:
        return {
            "kyc_status": "not_started",
            "message": "KYC verification has not started.",
        }

    return {
        "kyc_status": record.status,
        "identity_type": record.identity_type,
        "masked_identifier": record.masked_identifier,
        "provider": record.provider,
        "message": "KYC status retrieved successfully.",
    }
