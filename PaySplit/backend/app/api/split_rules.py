from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.models import User, Wallet, Beneficiary, SplitRule
from app.api.auth import get_kyc_approved_user
from app.schemas.split_rule import (
    SplitRuleCreate,
    SplitRuleResponse,
)

router = APIRouter(prefix="/split-rules", tags=["Split Rules"])


@router.post("/", response_model=SplitRuleResponse, status_code=201)
def create_split_rule(
    data: SplitRuleCreate,
    current_user: User = Depends(get_kyc_approved_user),
    db: Session = Depends(get_db),
):
    if data.wallet_id is not None:
        destination = db.query(Wallet).filter(
            Wallet.id == data.wallet_id,
            Wallet.user_id == current_user.id,
        ).first()

        if not destination:
            raise HTTPException(status_code=404, detail="Wallet not found")

    if data.beneficiary_id is not None:
        destination = db.query(Beneficiary).filter(
            Beneficiary.id == data.beneficiary_id,
            Beneficiary.user_id == current_user.id,
        ).first()

        if not destination:
            raise HTTPException(status_code=404, detail="Beneficiary not found")

    rule = SplitRule(
        user_id=current_user.id,
        wallet_id=data.wallet_id,
        beneficiary_id=data.beneficiary_id,
        name=data.name,
        allocation_type=data.allocation_type,
        value=data.value,
        priority=data.priority,
        is_active=False,
    )

    db.add(rule)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="A split rule already exists for this destination",
        )

    db.refresh(rule)
    return rule


@router.get("/", response_model=list[SplitRuleResponse])
def get_split_rules(
    current_user: User = Depends(get_kyc_approved_user),
    db: Session = Depends(get_db),
):
    return db.query(SplitRule).filter(
        SplitRule.user_id == current_user.id
    ).order_by(
        SplitRule.priority.asc(),
        SplitRule.created_at.asc(),
        SplitRule.id.asc(),
    ).all()


@router.put("/{rule_id}/activate", response_model=SplitRuleResponse)
def activate_split_rule(
    rule_id: int,
    current_user: User = Depends(get_kyc_approved_user),
    db: Session = Depends(get_db),
):
    rule = db.query(SplitRule).filter(
        SplitRule.id == rule_id,
        SplitRule.user_id == current_user.id,
    ).first()

    if not rule:
        raise HTTPException(status_code=404, detail="Split rule not found")

    rule.is_active = True
    db.commit()
    db.refresh(rule)

    return rule


@router.put("/{rule_id}/deactivate", response_model=SplitRuleResponse)
def deactivate_split_rule(
    rule_id: int,
    current_user: User = Depends(get_kyc_approved_user),
    db: Session = Depends(get_db),
):
    rule = db.query(SplitRule).filter(
        SplitRule.id == rule_id,
        SplitRule.user_id == current_user.id,
    ).first()

    if not rule:
        raise HTTPException(status_code=404, detail="Split rule not found")

    rule.is_active = False
    db.commit()
    db.refresh(rule)

    return rule