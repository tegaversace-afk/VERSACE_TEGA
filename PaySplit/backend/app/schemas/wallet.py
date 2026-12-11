from pydantic import BaseModel, Field, ConfigDict


class WalletCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    category: str = Field(min_length=2, max_length=50)
    target_amount_kobo: int | None = Field(default=None, gt=0)
    description: str | None = Field(default=None, max_length=500)


class WalletResponse(BaseModel):
    id: int
    name: str
    category: str
    target_amount_kobo: int | None
    description: str | None
    current_balance_kobo: int = 0

    model_config = ConfigDict(from_attributes=True)