from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, KYCRecord
from app.api.auth import get_admin_user
from pydantic import BaseModel, Field
from app.models import (
    SalaryAccount,
    SalaryPayment,
    Transaction,
    LedgerAccount,
    LedgerEntry,
    SplitExecution,
)
from app.services.payment_processor import process_confirmed_salary_payment
from sqlalchemy.exc import IntegrityError


router = APIRouter(prefix="/admin", tags=["Admin"])


class KYCReviewRequest(BaseModel):
    decision: Literal["approved", "rejected"]
    reason: str | None = None


@router.get("/kyc/pending")
def get_pending_kyc(
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    records = db.query(KYCRecord).filter(
        KYCRecord.status == "pending"
    ).all()

    return [
        {
            "user_id": record.user_id,
            "identity_type": record.identity_type,
            "masked_identifier": record.masked_identifier,
            "submitted_at": record.submitted_at,
            "status": record.status,
        }
        for record in records
    ]


@router.put("/kyc/{user_id}/review")
def review_kyc(
    user_id: int,
    data: KYCReviewRequest,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    record = db.query(KYCRecord).filter(
        KYCRecord.user_id == user_id
    ).first()

    if not record:
        raise HTTPException(
            status_code=404,
            detail="KYC record not found",
        )

    if record.status != "pending":
        raise HTTPException(
            status_code=400,
            detail="Only pending KYC submissions can be reviewed",
        )

    if data.decision == "rejected" and not data.reason:
        raise HTTPException(
            status_code=400,
            detail="A rejection reason is required",
        )

    record.status = data.decision
    record.reviewed_at = datetime.now(timezone.utc)

    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if user:
        user.kyc_status = data.decision

    db.commit()

    return {
        "user_id": user_id,
        "kyc_status": data.decision,
        "reviewed_by": admin.id,
        "reason": data.reason,
        "message": f"KYC submission {data.decision} successfully.",
    }

class TestSalaryPaymentRequest(BaseModel):
    user_id: int = Field(gt=0)
    amount_kobo: int = Field(gt=0)
    event_id: str = Field(min_length=8, max_length=150)


@router.post("/test-salary-payment")
def create_test_salary_payment(
    data: TestSalaryPaymentRequest,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(
        User.id == data.user_id,
        User.is_email_verified.is_(True),
        User.is_active.is_(True),
    ).first()

    if not user:
        raise HTTPException(
            status_code=404,
            detail="Verified user not found",
        )

    salary_account = db.query(SalaryAccount).filter(
        SalaryAccount.user_id == user.id,
        SalaryAccount.status == "active",
    ).first()

    if not salary_account:
        raise HTTPException(
            status_code=400,
            detail="User does not have an active salary account",
        )

    existing_payment = db.query(SalaryPayment).filter(
        SalaryPayment.provider_event_id == data.event_id
    ).first()

    if existing_payment:
        try:
            result = process_confirmed_salary_payment(
                db,
                existing_payment,
            )
        except ValueError as error:
            raise HTTPException(status_code=400, detail=str(error))

        return {
            "message": "Existing salary payment retrieved",
            "payment_id": existing_payment.id,
            "processing_result": result,
        }

    payment = SalaryPayment(
        user_id=user.id,
        provider="admin_test_simulation",
        provider_reference=f"TEST-{data.event_id}",
        provider_event_id=data.event_id,
        amount_kobo=data.amount_kobo,
        status="confirmed",
    )

    db.add(payment)

    try:
        db.commit()
        db.refresh(payment)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Salary payment reference already exists",
        )

    try:
        result = process_confirmed_salary_payment(db, payment)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    return {
        "message": "Test salary payment processed",
        "payment_id": payment.id,
        "processing_result": result,
        "initiated_by_admin": admin.id,
    }

@router.post("/test-salary-account/{user_id}")
def provision_test_salary_account(
    user_id: int,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(
        User.id == user_id,
        User.is_email_verified.is_(True),
        User.is_active.is_(True),
    ).first()

    if not user:
        raise HTTPException(status_code=404, detail="Verified user not found")

    account = db.query(SalaryAccount).filter(
        SalaryAccount.user_id == user_id
    ).first()

    if account:
        if account.status == "active":
            return {
                "message": "Salary account already active",
                "account_id": account.id,
                "status": account.status,
            }

        raise HTTPException(
            status_code=409,
            detail="A salary account already exists and is not active",
        )

    account = SalaryAccount(
        user_id=user_id,
        account_number=f"TEST{user_id:06d}",
        bank_name="PaySplit Test Bank",
        account_name=f"{user.first_name} {user.last_name}",
        provider="test_simulation",
        provider_reference=f"TEST-ACCOUNT-{user_id}",
        status="active",
    )

    db.add(account)
    db.commit()
    db.refresh(account)

    return {
        "message": "Test salary account provisioned",
        "account_id": account.id,
        "account_number": account.account_number,
        "status": account.status,
        "simulation_only": True,
        "created_by_admin": admin.id,
    }

class SimulatedTransferStatusRequest(BaseModel):
    status: Literal["successful", "failed"]


@router.put("/transactions/{transaction_id}/simulate-status")
def simulate_transfer_status(
    transaction_id: int,
    data: SimulatedTransferStatusRequest,
    admin: User = Depends(get_admin_user),
    db: Session = Depends(get_db),
):
    transaction = db.query(Transaction).filter(
        Transaction.id == transaction_id,
    ).with_for_update().first()

    if not transaction:
        raise HTTPException(
            status_code=404,
            detail="Transaction not found",
        )

    if transaction.transaction_type != "salary_allocation":
        raise HTTPException(
            status_code=400,
            detail="This is not a salary allocation transaction",
        )

    if transaction.destination_type != "beneficiary":
        raise HTTPException(
            status_code=400,
            detail="Only beneficiary transfers are supported",
        )

    if transaction.status != "pending":
        raise HTTPException(
            status_code=409,
            detail=f"Transaction is already {transaction.status}",
        )

    beneficiary_account = db.query(LedgerAccount).filter(
        LedgerAccount.user_id == transaction.user_id,
        LedgerAccount.name == f"beneficiary_{transaction.destination_id}",
        LedgerAccount.account_type == "beneficiary_payable",
    ).first()

    unallocated_account = db.query(LedgerAccount).filter(
        LedgerAccount.user_id == transaction.user_id,
        LedgerAccount.name == "unallocated_salary",
        LedgerAccount.account_type == "liability",
    ).first()

    if not beneficiary_account or not unallocated_account:
        raise HTTPException(
            status_code=400,
            detail="Required ledger accounts were not found",
        )

    settlement = Transaction(
        user_id=transaction.user_id,
        execution_id=transaction.execution_id,
        transaction_type="transfer_settlement",
        destination_type="beneficiary",
        destination_id=transaction.destination_id,
        amount_kobo=transaction.amount_kobo,
        reference=f"settlement-{transaction.id}",
        status="confirmed",
        description="Simulated beneficiary transfer settlement",
    )

    db.add(settlement)
    db.flush()

    if data.status == "successful":
        debit_account = beneficiary_account
        credit_account = db.query(LedgerAccount).filter(
            LedgerAccount.user_id == transaction.user_id,
            LedgerAccount.name == "simulated_salary_collection",
            LedgerAccount.account_type == "asset",
        ).first()

        if not credit_account:
            raise HTTPException(
                status_code=400,
                detail="Collection ledger account not found",
            )

    else:
        debit_account = beneficiary_account
        credit_account = unallocated_account

        execution = db.query(SplitExecution).filter(
        SplitExecution.id == transaction.execution_id,
        SplitExecution.user_id == transaction.user_id,
        ).with_for_update().first()

        if not execution:
            raise HTTPException(
            status_code=404,
            detail="Split execution not found",
            )

        execution.allocated_amount_kobo -= transaction.amount_kobo
        execution.remaining_amount_kobo += transaction.amount_kobo

    db.add_all([
        LedgerEntry(
            transaction_id=settlement.id,
            ledger_account_id=debit_account.id,
            debit_kobo=transaction.amount_kobo,
            credit_kobo=0,
        ),
        LedgerEntry(
            transaction_id=settlement.id,
            ledger_account_id=credit_account.id,
            debit_kobo=0,
            credit_kobo=transaction.amount_kobo,
        ),
    ])

    transaction.status = data.status

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise

    return {
        "message": "Simulated transfer status updated",
        "transaction_id": transaction.id,
        "new_status": transaction.status,
        "settlement_transaction_id": settlement.id,
        "amount_kobo": transaction.amount_kobo,
        "simulation_only": True,
        "updated_by_admin": admin.id,
    }