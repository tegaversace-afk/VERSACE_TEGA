from typing import Literal

from pydantic import BaseModel, Field, field_validator


class KYCSubmitRequest(BaseModel):
    identity_type: Literal["BVN", "NIN"]
    identity_number: str = Field(
        min_length=11,
        max_length=11,
    )

    @field_validator("identity_number")
    @classmethod
    def validate_identity_number(cls, value):
        if not value.isdigit():
            raise ValueError(
                "Identity number must contain exactly 11 digits"
            )
        return value


class KYCResponse(BaseModel):
    kyc_status: str
    identity_type: str | None = None
    masked_identifier: str | None = None
    provider: str | None = None
    message: str
