from typing import Optional, List
from datetime import datetime, date
from sqlalchemy import (
    String,
    Integer,
    BigInteger,
    Boolean,
    DateTime,
    Date,
    ForeignKey,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from fastapi_arca.database import Base
from fastapi_arca.models.base_types import GenericArcaType


class TaxPayer(Base):
    __tablename__ = "arca_taxpayers"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(32))
    cuit: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    is_sandboxed: Mapped[bool] = mapped_column(Boolean, default=True)
    certificate_expiration: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    active_since: Mapped[date] = mapped_column(Date)

    # File paths
    key_path: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    certificate_path: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    logo_path: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    # Relationships
    points_of_sales: Mapped[List["PointOfSales"]] = relationship(
        back_populates="owner", cascade="all, delete-orphan"
    )
    auth_tickets: Mapped[List["AuthTicket"]] = relationship(
        back_populates="owner", cascade="all, delete-orphan"
    )

    def __repr__(self):
        return f"<TaxPayer(name={self.name}, cuit={self.cuit})>"


class PointOfSales(Base):
    __tablename__ = "arca_point_of_sales"

    id: Mapped[int] = mapped_column(primary_key=True)
    number: Mapped[int] = mapped_column(Integer)
    issuance_type: Mapped[str] = mapped_column(String(200))
    blocked: Mapped[bool] = mapped_column(Boolean, default=False)
    drop_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    owner_id: Mapped[int] = mapped_column(ForeignKey("arca_taxpayers.id"))
    owner: Mapped["TaxPayer"] = relationship(back_populates="points_of_sales")

    # PDF fields
    issuing_name: Mapped[str] = mapped_column(String(128), default="")
    issuing_address: Mapped[str] = mapped_column(Text, default="")
    issuing_email: Mapped[str] = mapped_column(String(128), default="")
    vat_condition: Mapped[str] = mapped_column(String(48), default="")
    gross_income_condition: Mapped[str] = mapped_column(String(48), default="")
    sales_terms: Mapped[str] = mapped_column(String(48), default="")

    # Relationship to Receipts (defined in receipt.py, but we can declare back_populates here)
    receipts: Mapped[List["Receipt"]] = relationship(back_populates="point_of_sales")

    def __repr__(self):
        return f"<PointOfSales(number={self.number}, owner={self.owner_id})>"
