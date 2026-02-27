from typing import Optional, List
from datetime import date, datetime
from decimal import Decimal
from sqlalchemy import (
    String,
    Integer,
    BigInteger,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Numeric,
    Table,
    Column,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from fastapi_arca.database import Base
from fastapi_arca.models.base_types import (
    GenericArcaType,
    ReceiptType,
    ConceptType,
    DocumentType,
    CurrencyType,
    VatType,
    TaxType,
    OptionalType,
    ClientVatCondition,
)
from fastapi_arca.models.taxpayer import PointOfSales

# Association table for related receipts
receipt_related_receipts = Table(
    "arca_receipt_related_receipts",
    Base.metadata,
    Column(
        "from_receipt_id", Integer, ForeignKey("arca_receipts.id"), primary_key=True
    ),
    Column("to_receipt_id", Integer, ForeignKey("arca_receipts.id"), primary_key=True),
)

# Association table for Receipt <-> Observation
receipt_observations = Table(
    "arca_receipt_observations_association",
    Base.metadata,
    Column(
        "receipt_validation_id",
        Integer,
        ForeignKey("arca_receipt_validations.id"),
        primary_key=True,
    ),
    Column(
        "observation_id", Integer, ForeignKey("arca_observations.id"), primary_key=True
    ),
)


class Receipt(Base):
    __tablename__ = "arca_receipts"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Foreign Keys
    point_of_sales_id: Mapped[int] = mapped_column(ForeignKey("arca_point_of_sales.id"))
    receipt_type_id: Mapped[int] = mapped_column(ForeignKey("arca_receipt_types.id"))
    concept_id: Mapped[int] = mapped_column(ForeignKey("arca_concept_types.id"))
    document_type_id: Mapped[int] = mapped_column(ForeignKey("arca_document_types.id"))
    currency_id: Mapped[int] = mapped_column(ForeignKey("arca_currency_types.id"))
    client_vat_condition_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("arca_client_vat_conditions.id"), nullable=True
    )

    # Fields
    document_number: Mapped[int] = mapped_column(BigInteger)
    receipt_number: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True
    )  # Assigned during validation
    issued_date: Mapped[date] = mapped_column(Date)
    total_amount: Mapped[Decimal] = mapped_column(Numeric(15, 2))
    net_untaxed: Mapped[Decimal] = mapped_column(Numeric(15, 2))
    net_taxed: Mapped[Decimal] = mapped_column(Numeric(15, 2))
    exempt_amount: Mapped[Decimal] = mapped_column(Numeric(15, 2))
    service_start: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    service_end: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    expiration_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    currency_quote: Mapped[Decimal] = mapped_column(Numeric(10, 6), default=1)

    # Relationships
    point_of_sales: Mapped["PointOfSales"] = relationship(back_populates="receipts")
    receipt_type: Mapped["ReceiptType"] = relationship()
    concept: Mapped["ConceptType"] = relationship()
    document_type: Mapped["DocumentType"] = relationship()
    currency: Mapped["CurrencyType"] = relationship()
    client_vat_condition: Mapped[Optional["ClientVatCondition"]] = relationship()

    entries: Mapped[List["ReceiptEntry"]] = relationship(
        back_populates="receipt", cascade="all, delete-orphan"
    )
    taxes: Mapped[List["Tax"]] = relationship(
        back_populates="receipt", cascade="all, delete-orphan"
    )
    vats: Mapped[List["Vat"]] = relationship(
        back_populates="receipt", cascade="all, delete-orphan"
    )
    optionals: Mapped[List["OptionalParam"]] = relationship(
        back_populates="receipt", cascade="all, delete-orphan"
    )

    validation: Mapped[Optional["ReceiptValidation"]] = relationship(
        back_populates="receipt", uselist=False, cascade="all, delete-orphan"
    )

    related_receipts: Mapped[List["Receipt"]] = relationship(
        "Receipt",
        secondary=receipt_related_receipts,
        primaryjoin=id == receipt_related_receipts.c.from_receipt_id,
        secondaryjoin=id == receipt_related_receipts.c.to_receipt_id,
    )

    def __repr__(self):
        return f"<Receipt(number={self.receipt_number}, total={self.total_amount})>"


class ReceiptEntry(Base):
    __tablename__ = "arca_receipt_entries"

    id: Mapped[int] = mapped_column(primary_key=True)
    receipt_id: Mapped[int] = mapped_column(ForeignKey("arca_receipts.id"))
    vat_type_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("arca_vat_types.id"), nullable=True
    )  # Use ID instead of full obj for simplicity in creating? No, relation is better.

    description: Mapped[str] = mapped_column(String(128))
    quantity: Mapped[Decimal] = mapped_column(Numeric(15, 2))
    unit_price: Mapped[Decimal] = mapped_column(Numeric(15, 2))
    amount: Mapped[Decimal] = mapped_column(
        Numeric(15, 2)
    )  # Total line amount (qty * price) - discount

    receipt: Mapped["Receipt"] = relationship(back_populates="entries")
    vat_type: Mapped[Optional["VatType"]] = relationship()


class Tax(Base):
    __tablename__ = "arca_taxes"

    id: Mapped[int] = mapped_column(primary_key=True)
    receipt_id: Mapped[int] = mapped_column(ForeignKey("arca_receipts.id"))
    tax_type_id: Mapped[int] = mapped_column(ForeignKey("arca_tax_types.id"))

    description: Mapped[str] = mapped_column(String(80))
    base_amount: Mapped[Decimal] = mapped_column(Numeric(15, 2))
    aliquot: Mapped[Decimal] = mapped_column(Numeric(5, 2))
    amount: Mapped[Decimal] = mapped_column(Numeric(15, 2))

    receipt: Mapped["Receipt"] = relationship(back_populates="taxes")
    tax_type: Mapped["TaxType"] = relationship()


class Vat(Base):
    __tablename__ = "arca_vats"

    id: Mapped[int] = mapped_column(primary_key=True)
    receipt_id: Mapped[int] = mapped_column(ForeignKey("arca_receipts.id"))
    vat_type_id: Mapped[int] = mapped_column(ForeignKey("arca_vat_types.id"))

    base_amount: Mapped[Decimal] = mapped_column(Numeric(15, 2))
    amount: Mapped[Decimal] = mapped_column(Numeric(15, 2))

    receipt: Mapped["Receipt"] = relationship(back_populates="vats")
    vat_type: Mapped["VatType"] = relationship()


class OptionalParam(Base):
    """Renamed from Optional to OptionalParam to avoid keyword conflict"""

    __tablename__ = "arca_optionals"

    id: Mapped[int] = mapped_column(primary_key=True)
    receipt_id: Mapped[int] = mapped_column(ForeignKey("arca_receipts.id"))
    optional_type_id: Mapped[int] = mapped_column(ForeignKey("arca_optional_types.id"))

    value: Mapped[str] = mapped_column(String(250))

    receipt: Mapped["Receipt"] = relationship(back_populates="optionals")
    optional_type: Mapped["OptionalType"] = relationship()


class Observation(Base):
    __tablename__ = "arca_observations"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[int] = mapped_column(Integer)
    message: Mapped[str] = mapped_column(String(255))


class ReceiptValidation(Base):
    __tablename__ = "arca_receipt_validations"

    id: Mapped[int] = mapped_column(primary_key=True)
    receipt_id: Mapped[int] = mapped_column(ForeignKey("arca_receipts.id"), unique=True)

    cae: Mapped[str] = mapped_column(String(14))  # Authorization Code
    cae_expiration: Mapped[date] = mapped_column(Date)
    processed_date: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    result: Mapped[str] = mapped_column(
        String(1)
    )  # A: Approved, R: Rejected, P: Partial

    receipt: Mapped["Receipt"] = relationship(back_populates="validation")
    observations: Mapped[List["Observation"]] = relationship(
        secondary=receipt_observations
    )
