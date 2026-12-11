from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, field_validator
from sqlmodel import Session, select

from backend.auth import hash_pin, require_owner, validate_pin
from backend.db import get_session
from backend.models import Truck, User

router = APIRouter(tags=["owner"])


class DriverIn(BaseModel):
    name: str
    phone: str
    pin: str

    @field_validator("name", "phone")
    @classmethod
    def not_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("must not be empty")
        return v

    @field_validator("pin")
    @classmethod
    def check_pin(cls, v: str) -> str:
        return validate_pin(v)


class DriverOut(BaseModel):
    id: int
    name: str
    phone: str


class TruckIn(BaseModel):
    number: str
    driver_id: int | None = None

    @field_validator("number")
    @classmethod
    def clean_number(cls, v: str) -> str:
        v = v.strip().upper()
        if not v:
            raise ValueError("must not be empty")
        return v


class TruckPatch(BaseModel):
    driver_id: int | None


class TruckOut(BaseModel):
    id: int
    number: str
    driver_id: int | None
    driver_name: str | None


def _driver_in_company(session: Session, driver_id: int, company_id: int) -> User:
    driver = session.get(User, driver_id)
    if driver is None or driver.company_id != company_id or driver.role != "driver":
        raise HTTPException(status_code=404, detail="Driver not found")
    return driver


def _ensure_driver_free(session: Session, driver_id: int, truck_id: int | None = None) -> None:
    taken = session.exec(select(Truck).where(Truck.driver_id == driver_id)).first()
    if taken is not None and taken.id != truck_id:
        raise HTTPException(status_code=409, detail="Driver already has a truck")


def _truck_out(session: Session, truck: Truck) -> TruckOut:
    driver = session.get(User, truck.driver_id) if truck.driver_id else None
    return TruckOut(
        id=truck.id,
        number=truck.number,
        driver_id=truck.driver_id,
        driver_name=driver.name if driver else None,
    )


@router.post("/drivers", response_model=DriverOut, status_code=status.HTTP_201_CREATED)
def add_driver(
    body: DriverIn,
    owner: User = Depends(require_owner),
    session: Session = Depends(get_session),
):
    if session.exec(select(User).where(User.phone == body.phone)).first():
        raise HTTPException(status_code=409, detail="Phone already registered")
    driver = User(
        company_id=owner.company_id,
        name=body.name,
        phone=body.phone,
        pin_hash=hash_pin(body.pin),
        role="driver",
    )
    session.add(driver)
    session.commit()
    session.refresh(driver)
    return DriverOut(id=driver.id, name=driver.name, phone=driver.phone)


@router.get("/drivers", response_model=list[DriverOut])
def list_drivers(owner: User = Depends(require_owner), session: Session = Depends(get_session)):
    drivers = session.exec(
        select(User)
        .where(User.company_id == owner.company_id, User.role == "driver")
        .order_by(User.name)
    ).all()
    return [DriverOut(id=d.id, name=d.name, phone=d.phone) for d in drivers]


@router.post("/trucks", response_model=TruckOut, status_code=status.HTTP_201_CREATED)
def add_truck(
    body: TruckIn,
    owner: User = Depends(require_owner),
    session: Session = Depends(get_session),
):
    exists = session.exec(
        select(Truck).where(Truck.company_id == owner.company_id, Truck.number == body.number)
    ).first()
    if exists:
        raise HTTPException(status_code=409, detail="Truck number already added")
    if body.driver_id is not None:
        _driver_in_company(session, body.driver_id, owner.company_id)
        _ensure_driver_free(session, body.driver_id)
    truck = Truck(company_id=owner.company_id, number=body.number, driver_id=body.driver_id)
    session.add(truck)
    session.commit()
    session.refresh(truck)
    return _truck_out(session, truck)


@router.get("/trucks", response_model=list[TruckOut])
def list_trucks(owner: User = Depends(require_owner), session: Session = Depends(get_session)):
    trucks = session.exec(
        select(Truck).where(Truck.company_id == owner.company_id).order_by(Truck.number)
    ).all()
    return [_truck_out(session, t) for t in trucks]


@router.patch("/trucks/{truck_id}", response_model=TruckOut)
def update_truck(
    truck_id: int,
    body: TruckPatch,
    owner: User = Depends(require_owner),
    session: Session = Depends(get_session),
):
    truck = session.get(Truck, truck_id)
    if truck is None or truck.company_id != owner.company_id:
        raise HTTPException(status_code=404, detail="Truck not found")
    if body.driver_id is not None:
        _driver_in_company(session, body.driver_id, owner.company_id)
        _ensure_driver_free(session, body.driver_id, truck.id)
    truck.driver_id = body.driver_id
    session.add(truck)
    session.commit()
    session.refresh(truck)
    return _truck_out(session, truck)
