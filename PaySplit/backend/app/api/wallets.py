from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, Wallet
from app.api.auth import get_kyc_approved_user
from app.schemas.wallet import WalletCreate, WalletResponse


router = APIRouter(prefix="/wallets", tags=["Wallets"])


@router.post("/", response_model=WalletResponse, status_code=201)
def create_wallet(
    data: WalletCreate,
    current_user: User = Depends(get_kyc_approved_user),
    db: Session = Depends(get_db),
):
    wallet = Wallet(
        user_id=current_user.id,
        name=data.name,
        category=data.category,
        target_amount_kobo=data.target_amount_kobo,
        description=data.description,
    )

    db.add(wallet)
    db.commit()
    db.refresh(wallet)

    return wallet


@router.get("/", response_model=list[WalletResponse])
def get_wallets(
    current_user: User = Depends(get_kyc_approved_user),
    db: Session = Depends(get_db),
):
    return db.query(Wallet).filter(
        Wallet.user_id == current_user.id
    ).all()


@router.get("/{wallet_id}", response_model=WalletResponse)
def get_wallet(
    wallet_id: int,
    current_user: User = Depends(get_kyc_approved_user),
    db: Session = Depends(get_db),
):
    wallet = db.query(Wallet).filter(
        Wallet.id == wallet_id,
        Wallet.user_id == current_user.id,
    ).first()

    if not wallet:
        raise HTTPException(
            status_code=404,
            detail="Wallet not found",
        )

    return wallet