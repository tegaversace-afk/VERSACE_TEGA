from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models import Request
from backend.app.schemas import RequestCreate, RequestResponse


router = APIRouter(
    prefix="/requests",
    tags=["Requests"]
)


@router.post(
    "/",
    response_model=RequestResponse,
    status_code=status.HTTP_201_CREATED
)
def create_request(
    request_data: RequestCreate,
    db: Session = Depends(get_db)
):
    new_request = Request(**request_data.model_dump())

    db.add(new_request)
    db.commit()
    db.refresh(new_request)

    return new_request


@router.get(
    "/",
    response_model=list[RequestResponse]
)
def get_all_requests(db: Session = Depends(get_db)):
    return db.query(Request).order_by(Request.id).all()