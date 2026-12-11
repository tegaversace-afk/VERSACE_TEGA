from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database import get_db
from app.models import User, Wallet, LedgerAccount, LedgerEntry
from app.api.auth import get_kyc_approved_user
from app.schemas.wallet import WalletCreate, WalletResponse


router = APIRouter(prefix="/wallets", tags=["Wallets"])


def get_wallet_balance(db: Session, wallet_id: int, user_id: int) -> int:
    account_name = f"wallet_{wallet_id}"

    account = db.query(LedgerAccount).filter(
        LedgerAccount.user_id == user_id,
        LedgerAccount.name == account_name,
        LedgerAccount.account_type == "wallet_liability",
    ).first()

    if not account:
        return 0

    totals = db.query(
        func.coalesce(func.sum(LedgerEntry.credit_kobo), 0),
        func.coalesce(func.sum(LedgerEntry.debit_kobo), 0),
    ).filter(
        LedgerEntry.ledger_account_id == account.id
    ).first()

    return int(totals[0] - totals[1])


def wallet_response(db: Session, wallet: Wallet) -> dict:
    return {
        "id": wallet.id,
        "name": wallet.name,
        "category": wallet.category,
        "target_amount_kobo": wallet.target_amount_kobo,
        "description": wallet.description,
        "current_balance_kobo": get_wallet_balance(
            db, wallet.id, wallet.user_id
        ),
    }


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

    return wallet_response(db, wallet)


@router.get("/", response_model=list[WalletResponse])
def get_wallets(
    current_user: User = Depends(get_kyc_approved_user),
    db: Session = Depends(get_db),
):
    wallets = db.query(Wallet).filter(
        Wallet.user_id == current_user.id
    ).all()

    return [
        wallet_response(db, wallet)
        for wallet in wallets
    ]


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

    return wallet_response(db, wallet)