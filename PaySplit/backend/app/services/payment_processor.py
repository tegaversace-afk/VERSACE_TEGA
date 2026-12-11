from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models import (
    SalaryPayment,
    SplitRule,
    SplitExecution,
    Transaction,
    Notification,
    LedgerAccount,
    LedgerEntry,
)
from app.services.split_engine import calculate_allocations


def get_or_create_ledger_account(
    db: Session,
    user_id: int,
    name: str,
    account_type: str,
):
    account = db.query(LedgerAccount).filter(
        LedgerAccount.user_id == user_id,
        LedgerAccount.name == name,
        LedgerAccount.account_type == account_type,
    ).first()

    if account:
        return account

    account = LedgerAccount(
        user_id=user_id,
        name=name,
        account_type=account_type,
        currency="NGN",
    )

    db.add(account)
    db.flush()

    return account


def add_ledger_pair(
    db: Session,
    transaction_id: int,
    debit_account: LedgerAccount,
    credit_account: LedgerAccount,
    amount_kobo: int,
):
    if amount_kobo <= 0:
        raise ValueError("Ledger amount must be positive")

    db.add_all([
        LedgerEntry(
            transaction_id=transaction_id,
            ledger_account_id=debit_account.id,
            debit_kobo=amount_kobo,
            credit_kobo=0,
        ),
        LedgerEntry(
            transaction_id=transaction_id,
            ledger_account_id=credit_account.id,
            debit_kobo=0,
            credit_kobo=amount_kobo,
        ),
    ])


def process_confirmed_salary_payment(
    db: Session,
    payment: SalaryPayment,
):
    """
    Record a confirmed salary receipt and its allocations exactly once.

    This creates internal accounting records.
    It does not execute an external bank transfer.
    """

    if payment.status != "confirmed":
        raise ValueError("Only confirmed salary payments can be processed")

    if payment.amount_kobo <= 0:
        raise ValueError("Salary payment amount must be positive")

    idempotency_key = f"salary-payment-{payment.id}"

    existing = db.query(SplitExecution).filter(
        SplitExecution.idempotency_key == idempotency_key
    ).first()

    if existing:
        return {
            "message": "This salary payment has already been processed",
            "execution_id": existing.id,
            "status": existing.status,
            "allocated_amount_kobo": existing.allocated_amount_kobo,
            "remaining_amount_kobo": existing.remaining_amount_kobo,
        }

    rules = db.query(SplitRule).filter(
        SplitRule.user_id == payment.user_id,
        SplitRule.is_active.is_(True),
    ).order_by(
        SplitRule.priority.asc(),
        SplitRule.created_at.asc(),
        SplitRule.id.asc(),
    ).all()

    result = calculate_allocations(
        payment.amount_kobo,
        rules,
    )

    execution = SplitExecution(
        user_id=payment.user_id,
        salary_payment_id=payment.id,
        idempotency_key=idempotency_key,
        source_amount_kobo=payment.amount_kobo,
        allocated_amount_kobo=result["allocated_amount_kobo"],
        remaining_amount_kobo=result["remaining_amount_kobo"],
        status="recorded",
    )

    try:
        db.add(execution)
        db.flush()

        # Ledger accounts for the confirmed salary receipt.
        collection_account = get_or_create_ledger_account(
            db,
            payment.user_id,
            "simulated_salary_collection",
            "asset",
        )

        unallocated_account = get_or_create_ledger_account(
            db,
            payment.user_id,
            "unallocated_salary",
            "liability",
        )

        # Record the confirmed salary receipt.
        receipt_transaction = Transaction(
            user_id=payment.user_id,
            execution_id=execution.id,
            transaction_type="salary_received",
            destination_type="salary_account",
            destination_id=None,
            amount_kobo=payment.amount_kobo,
            reference=f"salary-{payment.id}-received",
            status="confirmed",
            description=(
                "Confirmed salary receipt recorded in simulated "
                "collection clearing."
            ),
        )

        db.add(receipt_transaction)
        db.flush()

        add_ledger_pair(
            db,
            receipt_transaction.id,
            collection_account,
            unallocated_account,
            payment.amount_kobo,
        )

        # Record the salary receipt notification.
        db.add(Notification(
            user_id=payment.user_id,
            title="Salary Received",
            message=(
                f"Your salary payment of "
                f"₦{payment.amount_kobo / 100:,.2f} "
                f"has been received and confirmed."
            ),
            notification_type="salary_received",
        ))

        for allocation in result["allocations"]:
            destination_type = (
                "wallet"
                if allocation["wallet_id"] is not None
                else "beneficiary"
            )

            destination_id = (
                allocation["wallet_id"]
                if allocation["wallet_id"] is not None
                else allocation["beneficiary_id"]
            )

            if destination_type == "wallet":
                destination_account = get_or_create_ledger_account(
                    db,
                    payment.user_id,
                    f"wallet_{destination_id}",
                    "wallet_liability",
                )
            else:
                destination_account = get_or_create_ledger_account(
                    db,
                    payment.user_id,
                    f"beneficiary_{destination_id}",
                    "beneficiary_payable",
                )

            transaction = Transaction(
                user_id=payment.user_id,
                execution_id=execution.id,
                transaction_type="salary_allocation",
                destination_type=destination_type,
                destination_id=destination_id,
                amount_kobo=allocation["amount_kobo"],
                reference=(
                    f"salary-{payment.id}-rule-{allocation['rule_id']}"
                ),
                status="pending",
                description=allocation["rule_name"],
            )

            db.add(transaction)
            db.flush()

            # Debit unallocated salary and credit its destination.
            add_ledger_pair(
                db,
                transaction.id,
                unallocated_account,
                destination_account,
                allocation["amount_kobo"],
            )

            db.add(Notification(
                user_id=payment.user_id,
                title="Salary Allocation Recorded",
                message=(
                    f"₦{allocation['amount_kobo'] / 100:,.2f} "
                    f"has been allocated to {allocation['rule_name']}. "
                    "This is a recorded allocation, not a completed "
                    "bank transfer."
                ),
                notification_type="allocation_recorded",
            ))

        db.commit()
        db.refresh(execution)

    except IntegrityError:
        db.rollback()

        existing = db.query(SplitExecution).filter(
            SplitExecution.idempotency_key == idempotency_key
        ).first()

        if existing:
            return {
                "message": "This salary payment has already been processed",
                "execution_id": existing.id,
                "status": existing.status,
                "allocated_amount_kobo": existing.allocated_amount_kobo,
                "remaining_amount_kobo": existing.remaining_amount_kobo,
            }

        raise

    return {
        "message": "Salary allocation and ledger records created successfully",
        "execution_id": execution.id,
        "status": execution.status,
        "salary_amount_kobo": execution.source_amount_kobo,
        "allocated_amount_kobo": execution.allocated_amount_kobo,
        "remaining_amount_kobo": execution.remaining_amount_kobo,
        "allocations": result["allocations"],
    }
