from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, Transaction
from app.api.auth import get_kyc_approved_user


router = APIRouter(
    prefix="/transactions",
    tags=["Transactions"],
)


def transaction_response(transaction):
    return {
        "id": transaction.id,
        "transaction_type": transaction.transaction_type,
        "destination_type": transaction.destination_type,
        "destination_id": transaction.destination_id,
        "amount_kobo": transaction.amount_kobo,
        "reference": transaction.reference,
        "status": transaction.status,
        "description": transaction.description,
        "created_at": transaction.created_at,
    }


@router.get("/")
def get_transactions(
    current_user: User = Depends(get_kyc_approved_user),
    db: Session = Depends(get_db),
):
    transactions = (
        db.query(Transaction)
        .filter(Transaction.user_id == current_user.id)
        .order_by(Transaction.created_at.desc())
        .all()
    )

    return [
        transaction_response(transaction)
        for transaction in transactions
    ]


@router.get("/{transaction_id}")
def get_transaction(
    transaction_id: int,
    current_user: User = Depends(get_kyc_approved_user),
    db: Session = Depends(get_db),
):
    transaction = db.query(Transaction).filter(
        Transaction.id == transaction_id,
        Transaction.user_id == current_user.id,
    ).first()

    if not transaction:
        raise HTTPException(
            status_code=404,
            detail="Transaction not found",
        )

    return transaction_response(transaction)