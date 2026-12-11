from sqlalchemy import (
    Column, Integer, String, Boolean, DateTime, ForeignKey,
    BigInteger, Text, UniqueConstraint, CheckConstraint,
    func
)
from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    phone = Column(String(30))
    country = Column(String(50), default="Nigeria")
    is_email_verified = Column(Boolean, default=False, nullable=False)
    kyc_status = Column(String(40), default="not_started", nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    is_admin = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class SalaryAccount(Base):
    __tablename__ = "salary_accounts"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    account_number = Column(String(30), unique=True)
    bank_name = Column(String(150))
    account_name = Column(String(150))
    provider = Column(String(50))
    provider_reference = Column(String(150))
    status = Column(String(40), default="pending", nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Wallet(Base):
    __tablename__ = "wallets"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    name = Column(String(100), nullable=False)
    category = Column(String(50), nullable=False)
    target_amount_kobo = Column(BigInteger)
    description = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Beneficiary(Base):
    __tablename__ = "beneficiaries"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    name = Column(String(150), nullable=False)
    category = Column(String(50), nullable=False)
    bank_name = Column(String(150), nullable=False)
    bank_code = Column(String(30))
    account_number = Column(String(30), nullable=False)
    account_name = Column(String(150))
    narration = Column(String(255))
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class SplitRule(Base):
    __tablename__ = "split_rules"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    wallet_id = Column(Integer, ForeignKey("wallets.id"), unique=True)
    beneficiary_id = Column(Integer, ForeignKey("beneficiaries.id"), unique=True)
    name = Column(String(120), nullable=False)
    allocation_type = Column(String(20), nullable=False)
    value = Column(BigInteger, nullable=False)
    priority = Column(Integer, default=5, nullable=False)
    is_active = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        CheckConstraint(
            "(wallet_id IS NOT NULL AND beneficiary_id IS NULL) OR "
            "(wallet_id IS NULL AND beneficiary_id IS NOT NULL)",
            name="one_split_destination"
        ),
        CheckConstraint("priority BETWEEN 1 AND 10", name="valid_priority"),
        CheckConstraint("value > 0", name="positive_rule_value"),
        CheckConstraint(
            "allocation_type IN ('fixed', 'percentage')",
            name="valid_allocation_type"
        ),
    )


class SalaryPayment(Base):
    __tablename__ = "salary_payments"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    provider = Column(String(50), nullable=False)
    provider_reference = Column(String(150), unique=True, nullable=False)
    provider_event_id = Column(String(150), unique=True)
    amount_kobo = Column(BigInteger, nullable=False)
    status = Column(String(30), default="pending", nullable=False)
    received_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class SplitExecution(Base):
    __tablename__ = "split_executions"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    salary_payment_id = Column(Integer, ForeignKey("salary_payments.id"))
    idempotency_key = Column(String(150), unique=True, nullable=False)
    source_amount_kobo = Column(BigInteger, nullable=False)
    allocated_amount_kobo = Column(BigInteger, default=0, nullable=False)
    remaining_amount_kobo = Column(BigInteger, nullable=False)
    status = Column(String(40), default="pending", nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    execution_id = Column(Integer, ForeignKey("split_executions.id"))
    transaction_type = Column(String(40), nullable=False)
    destination_type = Column(String(30))
    destination_id = Column(Integer)
    amount_kobo = Column(BigInteger, nullable=False)
    reference = Column(String(150), unique=True, nullable=False)
    status = Column(String(30), default="pending", nullable=False)
    description = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class LedgerAccount(Base):
    __tablename__ = "ledger_accounts"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), index=True)
    name = Column(String(120), nullable=False)
    account_type = Column(String(40), nullable=False)
    currency = Column(String(3), default="NGN", nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class LedgerEntry(Base):
    __tablename__ = "ledger_entries"

    id = Column(Integer, primary_key=True)
    transaction_id = Column(Integer, ForeignKey("transactions.id"), nullable=False)
    ledger_account_id = Column(Integer, ForeignKey("ledger_accounts.id"), nullable=False)
    debit_kobo = Column(BigInteger, default=0, nullable=False)
    credit_kobo = Column(BigInteger, default=0, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        CheckConstraint(
            "(debit_kobo > 0 AND credit_kobo = 0) OR "
            "(credit_kobo > 0 AND debit_kobo = 0)",
            name="valid_ledger_entry"
        ),
    )


class WebhookEvent(Base):
    __tablename__ = "webhook_events"

    id = Column(Integer, primary_key=True)
    provider = Column(String(50), nullable=False)
    event_id = Column(String(150), nullable=False)
    event_type = Column(String(100), nullable=False)
    processing_status = Column(String(30), default="received", nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("provider", "event_id", name="unique_provider_event"),
    )


class EmailVerificationToken(Base):
    __tablename__ = "email_verification_tokens"

    id = Column(Integer, primary_key=True)
    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )
    token_hash = Column(String(255), unique=True, nullable=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    used_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class KYCRecord(Base):
    __tablename__ = "kyc_records"

    id = Column(Integer, primary_key=True)
    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        unique=True,
        nullable=False,
        index=True,
    )
    identity_type = Column(String(10), nullable=False)
    masked_identifier = Column(String(20))
    provider = Column(String(50))
    provider_reference = Column(String(150), unique=True)
    status = Column(
        String(40),
        default="not_started",
        nullable=False,
    )
    submitted_at = Column(DateTime(timezone=True))
    reviewed_at = Column(DateTime(timezone=True))
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True)
    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False,
        index=True
    )

    title = Column(String(150), nullable=False)
    message = Column(Text, nullable=False)
    notification_type = Column(String(50), nullable=False)

    is_read = Column(Boolean, default=False, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )
