from typing import Literal

from pydantic import BaseModel, Field, ConfigDict, model_validator


class SplitRuleCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)

    wallet_id: int | None = Field(default=None, gt=0)
    beneficiary_id: int | None = Field(default=None, gt=0)

    allocation_type: Literal["fixed", "percentage"]

    value: int = Field(gt=0)

    priority: int = Field(default=5, ge=1, le=10)

    @model_validator(mode="after")
    def validate_rule(self):
        if (self.wallet_id is None) == (
            self.beneficiary_id is None
        ):
            raise ValueError(
                "Provide exactly one destination: wallet_id or beneficiary_id"
            )

        if (
            self.allocation_type == "percentage"
            and self.value > 100
        ):
            raise ValueError(
                "Percentage allocation cannot exceed 100"
            )

        return self


class SplitRuleResponse(BaseModel):
    id: int
    name: str
    wallet_id: int | None
    beneficiary_id: int | None
    allocation_type: str
    value: int
    priority: int
    is_active: bool

    model_config = ConfigDict(from_attributes=True)