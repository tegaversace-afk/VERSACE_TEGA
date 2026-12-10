from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, Beneficiary
from app.api.auth import get_kyc_approved_user
from app.schemas.beneficiary import (
    BeneficiaryCreate,
    BeneficiaryResponse,
)


router = APIRouter(
    prefix="/beneficiaries",
    tags=["Beneficiaries"],
)


def mask_account_number(value: str) -> str:
    return "*" * max(0, len(value) - 4) + value[-4:]


def serialize_beneficiary(beneficiary: Beneficiary):
    return {
        "id": beneficiary.id,
        "name": beneficiary.name,
        "category": beneficiary.category,
        "bank_name": beneficiary.bank_name,
        "bank_code": beneficiary.bank_code,
        "masked_account_number": mask_account_number(
            beneficiary.account_number
        ),
        "account_name": beneficiary.account_name,
        "narration": beneficiary.narration,
    }


@router.post(
    "/",
    response_model=BeneficiaryResponse,
    status_code=201,
)
def create_beneficiary(
    data: BeneficiaryCreate,
    current_user: User = Depends(get_kyc_approved_user),
    db: Session = Depends(get_db),
):
    beneficiary = Beneficiary(
        user_id=current_user.id,
        name=data.name,
        category=data.category,
        bank_name=data.bank_name,
        bank_code=data.bank_code,
        account_number=data.account_number,
        narration=data.narration,
    )

    db.add(beneficiary)
    db.commit()
    db.refresh(beneficiary)

    return serialize_beneficiary(beneficiary)


@router.get(
    "/",
    response_model=list[BeneficiaryResponse],
)
def get_beneficiaries(
    current_user: User = Depends(get_kyc_approved_user),
    db: Session = Depends(get_db),
):
    beneficiaries = db.query(Beneficiary).filter(
        Beneficiary.user_id == current_user.id
    ).all()

    return [
        serialize_beneficiary(item)
        for item in beneficiaries
    ]


@router.get(
    "/{beneficiary_id}",
    response_model=BeneficiaryResponse,
)
def get_beneficiary(
    beneficiary_id: int,
    current_user: User = Depends(get_kyc_approved_user),
    db: Session = Depends(get_db),
):
    beneficiary = db.query(Beneficiary).filter(
        Beneficiary.id == beneficiary_id,
        Beneficiary.user_id == current_user.id,
    ).first()

    if not beneficiary:
        raise HTTPException(
            status_code=404,
            detail="Beneficiary not found",
        )

    return serialize_beneficiary(beneficiary)