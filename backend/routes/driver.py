from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlmodel import Session, select

from backend.auth import require_driver
from backend.db import get_session
from backend.models import Truck, User

router = APIRouter(tags=["driver"])


class MyTruckOut(BaseModel):
    id: int
    number: str


@router.get("/my-truck", response_model=MyTruckOut | None)
def my_truck(driver: User = Depends(require_driver), session: Session = Depends(get_session)):
    truck = session.exec(
        select(Truck).where(Truck.driver_id == driver.id, Truck.company_id == driver.company_id)
    ).first()
    if truck is None:
        return None
    return MyTruckOut(id=truck.id, number=truck.number)
