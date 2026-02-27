from typing import Optional
from datetime import date
from sqlalchemy import String, Date, Integer
from sqlalchemy.orm import Mapped, mapped_column
from fastapi_arca.database import Base


class GenericArcaType(Base):
    __abstract__ = True

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(3), unique=True, index=True)
    description: Mapped[str] = mapped_column(String(250))
    valid_from: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    valid_to: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    def __repr__(self):
        return f"<{self.__class__.__name__}(code={self.code})>"


class ReceiptType(GenericArcaType):
    __tablename__ = "arca_receipt_types"


class ConceptType(GenericArcaType):
    __tablename__ = "arca_concept_types"


class DocumentType(GenericArcaType):
    __tablename__ = "arca_document_types"


class VatType(GenericArcaType):
    __tablename__ = "arca_vat_types"


class TaxType(GenericArcaType):
    __tablename__ = "arca_tax_types"


class CurrencyType(GenericArcaType):
    __tablename__ = "arca_currency_types"


class OptionalType(GenericArcaType):
    __tablename__ = "arca_optional_types"
    # Override code length to 4 for this specific type
    code: Mapped[str] = mapped_column(String(4), unique=True, index=True)


class ClientVatCondition(Base):
    __tablename__ = "arca_client_vat_conditions"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(3), unique=True, index=True)
    description: Mapped[str] = mapped_column(String(250))
    cmp_clase: Mapped[str] = mapped_column(String(10))

    def __repr__(self):
        return f"<ClientVatCondition(code={self.code})>"
