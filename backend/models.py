from sqlmodel import Field, SQLModel, UniqueConstraint


class Company(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    name: str


class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    company_id: int = Field(foreign_key="company.id", index=True)
    name: str
    phone: str = Field(unique=True, index=True)
    pin_hash: str
    role: str  # "owner" | "driver"


class Truck(SQLModel, table=True):
    __table_args__ = (UniqueConstraint("company_id", "number"),)

    id: int | None = Field(default=None, primary_key=True)
    company_id: int = Field(foreign_key="company.id", index=True)
    number: str
    # unique: one driver can have only one truck (NULLs are allowed many times)
    driver_id: int | None = Field(default=None, foreign_key="user.id", unique=True)
