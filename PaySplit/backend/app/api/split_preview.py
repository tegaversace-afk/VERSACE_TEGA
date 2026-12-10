from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User, SplitRule
from app.api.auth import get_kyc_approved_user
from app.services.split_engine import calculate_allocations

router = APIRouter(prefix="/split-preview", tags=["Split Preview"])


class SplitPreviewRequest(BaseModel):
    salary_amount_kobo: int = Field(gt=0)


@router.post("/")
def preview_salary_split(
    data: SplitPreviewRequest,
    current_user: User = Depends(get_kyc_approved_user),
    db: Session = Depends(get_db),
):
    rules = db.query(SplitRule).filter(
        SplitRule.user_id == current_user.id,
        SplitRule.is_active.is_(True),
    ).order_by(
        SplitRule.priority.asc(),
        SplitRule.created_at.asc(),
        SplitRule.id.asc(),
    ).all()

    try:
        result = calculate_allocations(
            data.salary_amount_kobo,
            rules,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    return result