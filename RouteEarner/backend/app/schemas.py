from pydantic import BaseModel, ConfigDict, Field
from typing import Literal


class DriverCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)

    phone: str = Field(
        min_length=7,
        max_length=20,
        pattern=r"^[0-9+]+$"
    )

    vehicle: str = Field(min_length=2, max_length=100)


class DriverResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    phone: str
    vehicle: str
    deliveries: int
    earnings: int
    wallet_balance: int
    available: bool
    online: bool


class RequestCreate(BaseModel):
    customer_name: str = Field(min_length=2, max_length=100)

    customer_phone: str = Field(
        min_length=7,
        max_length=20,
        pattern=r"^[0-9+]+$"
    )

    request_type: Literal["ride", "delivery"]

    pickup_location: str = Field(min_length=2, max_length=255)

    destination: str = Field(min_length=2, max_length=255)

    fare: int = Field(gt=0)

    payment_method: Literal["cash", "card"] = "cash"


class RequestResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    customer_name: str
    customer_phone: str
    request_type: str
    pickup_location: str
    destination: str
    fare: int
    payment_method: str
    status: str
    driver_id: int | None