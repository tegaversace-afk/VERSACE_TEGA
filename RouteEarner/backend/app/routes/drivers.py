from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models import Driver
from backend.app.schemas import DriverCreate, DriverResponse


router = APIRouter(
    prefix="/drivers",
    tags=["Drivers"]
)


@router.post(
    "/",
    response_model=DriverResponse,
    status_code=status.HTTP_201_CREATED
)
def register_driver(
    driver_data: DriverCreate,
    db: Session = Depends(get_db)
):
    existing_driver = db.query(Driver).filter(
        Driver.phone == driver_data.phone
    ).first()

    if existing_driver:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A driver with this phone number already exists."
        )

    new_driver = Driver(**driver_data.model_dump())

    db.add(new_driver)
    db.commit()
    db.refresh(new_driver)

    return new_driver


@router.get("/", response_model=list[DriverResponse])
def get_all_drivers(db: Session = Depends(get_db)):
    return db.query(Driver).order_by(Driver.id).all()


@router.get("/{driver_id}", response_model=DriverResponse)
def get_driver(driver_id: int, db: Session = Depends(get_db)):

    driver = db.query(Driver).filter(
        Driver.id == driver_id
    ).first()

    if driver is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Driver not found."
        )

    return driver