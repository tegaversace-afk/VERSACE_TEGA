from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models import (
    SalaryPayment,
    SplitRule,
    SplitExecution,
    Transaction,
)
from app.services.split_engine import calculate_allocations


def process_confirmed_salary_payment(
    db: Session,
    payment: SalaryPayment,
):
    """
    Record the allocation of a confirmed salary payment exactly once.

    This records pending allocations. It does not transfer money.
    """

    if payment.status != "confirmed":
        raise ValueError("Only confirmed salary payments can be processed")

    if payment.amount_kobo <= 0:
        raise ValueError("Salary payment amount must be positive")

    idempotency_key = f"salary-payment-{payment.id}"

    # Return the existing execution if this payment was already processed.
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

        db.commit()
        db.refresh(execution)

    except IntegrityError:
        db.rollback()

        # Another request may have processed this payment simultaneously.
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
        "message": "Salary allocation recorded successfully",
        "execution_id": execution.id,
        "status": execution.status,
        "salary_amount_kobo": execution.source_amount_kobo,
        "allocated_amount_kobo": execution.allocated_amount_kobo,
        "remaining_amount_kobo": execution.remaining_amount_kobo,
        "allocations": result["allocations"],
    }