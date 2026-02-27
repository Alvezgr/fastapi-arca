from datetime import date, datetime
from decimal import Decimal
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi_arca.models import (
    TaxPayer,
    PointOfSales,
    ReceiptType,
    ConceptType,
    DocumentType,
    CurrencyType,
    Receipt,
    ReceiptValidation,
    ReceiptEntry,
)


async def create_taxpayer(session: AsyncSession, cuit=20329642330) -> TaxPayer:
    tp = TaxPayer(
        name="Test Taxpayer",
        cuit=cuit,
        is_sandboxed=True,
        active_since=date(2020, 1, 1),
    )
    session.add(tp)
    await session.flush()
    return tp


async def create_pos(session: AsyncSession, owner: TaxPayer, number=1) -> PointOfSales:
    pos = PointOfSales(
        owner_id=owner.id,
        number=number,
        issuance_type="Electronic",
        vat_condition="IVA Responsable Inscripto",
    )
    session.add(pos)
    await session.flush()
    # Eager load owner
    await session.refresh(pos, ["owner"])
    return pos


async def create_receipt(
    session: AsyncSession, pos: PointOfSales, receipt_number=1
) -> Receipt:
    # Ensure types exist (loaded by load_metadata usually, but for tests we might need to mock or ensure fixture loaded)
    # I'll create them if not exist or assume they are there?
    # In 'conftest.py' I don't load metadata.
    # I should create them here for isolation.

    rt = ReceiptType(code="6", description="Factura B")  # Code 6 is Factura B
    ct = ConceptType(code="1", description="Productos")
    dt = DocumentType(code="96", description="DNI")
    cur = CurrencyType(code="PES", description="Pesos Argentinos")

    session.add_all([rt, ct, dt, cur])
    await session.flush()

    receipt = Receipt(
        point_of_sales_id=pos.id,
        receipt_type_id=rt.id,
        concept_id=ct.id,
        document_type_id=dt.id,
        currency_id=cur.id,
        document_number=203012345,
        receipt_number=receipt_number,
        issued_date=date(2021, 3, 2),
        total_amount=Decimal("130.00"),
        net_taxed=Decimal("100.00"),
        net_untaxed=Decimal("0.00"),
        exempt_amount=Decimal("0.00"),
        currency_quote=Decimal("1.0"),
    )
    session.add(receipt)
    await session.flush()

    # Eager load
    await session.refresh(
        receipt,
        [
            "point_of_sales",
            "receipt_type",
            "document_type",
            "currency",
            "entries",
            "validation",
        ],
    )
    # Also load owner
    await session.refresh(receipt.point_of_sales, ["owner"])

    return receipt


async def create_validation(
    session: AsyncSession, receipt: Receipt
) -> ReceiptValidation:
    val = ReceiptValidation(
        receipt_id=receipt.id,
        cae="67190616790549",
        cae_expiration=date(2021, 3, 12),
        processed_date=datetime(2021, 3, 2),
        result="A",
    )
    session.add(val)
    await session.flush()
    await session.refresh(receipt, ["validation"])  # Refresh receipt to see validation
    return val
