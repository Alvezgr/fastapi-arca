from typing import List, Optional
from datetime import date
from decimal import Decimal
from pydantic import BaseModel, ConfigDict


class ReceiptEntryCreate(BaseModel):
    description: str
    quantity: Decimal
    unit_price: Decimal
    vat_type_code: str  # We use code (e.g. "5" for 21%) to look up ID


class TaxCreate(BaseModel):
    tax_type_code: str
    description: str
    base_amount: Decimal
    aliquot: Decimal
    amount: Decimal


class VatCreate(BaseModel):
    vat_type_code: str
    base_amount: Decimal
    amount: Decimal


class ReceiptCreate(BaseModel):
    point_of_sales_number: int
    receipt_type_code: str
    concept_code: str
    document_type_code: str
    document_number: int
    currency_code: str = "PES"
    currency_quote: Decimal = Decimal("1.0")

    issued_date: date
    total_amount: Decimal
    net_untaxed: Decimal = Decimal("0")
    net_taxed: Decimal
    exempt_amount: Decimal = Decimal("0")

    service_start: Optional[date] = None
    service_end: Optional[date] = None
    expiration_date: Optional[date] = None

    entries: List[ReceiptEntryCreate]
    taxes: List[TaxCreate] = []
    vats: List[VatCreate] = []


class ReceiptValidationSchema(BaseModel):
    cae: str
    cae_expiration: date
    processed_date: date
    result: str


class ReceiptResponse(BaseModel):
    id: int
    receipt_number: Optional[int]
    total_amount: Decimal
    validation: Optional[ReceiptValidationSchema] = None

    model_config = ConfigDict(from_attributes=True)
