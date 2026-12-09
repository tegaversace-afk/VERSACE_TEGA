from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String
from sqlalchemy.sql import func

from backend.app.database import Base


class Driver(Base):
    __tablename__ = "drivers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    phone = Column(String(20), unique=True, nullable=False, index=True)
    vehicle = Column(String(100), nullable=False)

    deliveries = Column(Integer, default=0)
    earnings = Column(Integer, default=0)
    wallet_balance = Column(Integer, default=0)

    available = Column(Boolean, default=False)
    online = Column(Boolean, default=False)

    bonus = Column(Integer, default=0)
    fuel = Column(Integer, default=0)
    credited_bonus = Column(Integer, default=0)
    credited_fuel = Column(Integer, default=0)

    restriction_start_balance = Column(Integer, nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )


class Request(Base):
    __tablename__ = "requests"

    id = Column(Integer, primary_key=True, index=True)

    customer_name = Column(String(100), nullable=False)
    customer_phone = Column(String(20), nullable=False)

    request_type = Column(String(20), nullable=False)

    pickup_location = Column(String(255), nullable=False)
    destination = Column(String(255), nullable=False)

    fare = Column(Integer, nullable=False)

    payment_method = Column(String(20), nullable=False, default="cash")

    status = Column(String(20), nullable=False, default="Pending")

    driver_id = Column(Integer, ForeignKey("drivers.id"), nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )