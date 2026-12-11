from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, field_validator
from sqlmodel import Session, select

from backend.auth import create_token, get_current_user, hash_pin, validate_pin, verify_pin
from backend.db import get_session
from backend.models import Company, User

router = APIRouter(tags=["auth"])


class SignupOwnerIn(BaseModel):
    name: str
    phone: str
    pin: str
    company_name: str

    @field_validator("name", "phone", "company_name")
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


class LoginIn(BaseModel):
    phone: str
    pin: str


class TokenOut(BaseModel):
    token: str
    role: str


class MeOut(BaseModel):
    id: int
    name: str
    phone: str
    role: str
    company_id: int
    company_name: str


@router.post("/auth/signup-owner", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
def signup_owner(body: SignupOwnerIn, session: Session = Depends(get_session)):
    if session.exec(select(User).where(User.phone == body.phone)).first():
        raise HTTPException(status_code=409, detail="Phone already registered")
    company = Company(name=body.company_name)
    session.add(company)
    session.flush()
    user = User(
        company_id=company.id,
        name=body.name,
        phone=body.phone,
        pin_hash=hash_pin(body.pin),
        role="owner",
    )
    session.add(user)
    session.commit()
    session.refresh(user)
    return TokenOut(token=create_token(user), role=user.role)


@router.post("/auth/login", response_model=TokenOut)
def login(body: LoginIn, session: Session = Depends(get_session)):
    user = session.exec(select(User).where(User.phone == body.phone.strip())).first()
    if user is None or not verify_pin(body.pin, user.pin_hash):
        raise HTTPException(status_code=401, detail="Wrong phone or PIN")
    return TokenOut(token=create_token(user), role=user.role)


@router.get("/me", response_model=MeOut)
def me(user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    company = session.get(Company, user.company_id)
    return MeOut(
        id=user.id,
        name=user.name,
        phone=user.phone,
        role=user.role,
        company_id=user.company_id,
        company_name=company.name if company else "",
    )
