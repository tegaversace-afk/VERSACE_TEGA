from pydantic import BaseModel, Field, ConfigDict


class BeneficiaryCreate(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    category: str = Field(min_length=2, max_length=50)
    bank_name: str = Field(min_length=2, max_length=150)
    bank_code: str | None = Field(default=None, max_length=30)
    account_number: str = Field(min_length=10, max_length=30)
    narration: str | None = Field(default=None, max_length=255)


class BeneficiaryResponse(BaseModel):
    id: int
    name: str
    category: str
    bank_name: str
    bank_code: str | None
    masked_account_number: str
    account_name: str | None
    narration: str | None

    model_config = ConfigDict(from_attributes=True)