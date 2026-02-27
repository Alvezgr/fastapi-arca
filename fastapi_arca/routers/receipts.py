from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from fastapi_arca.database import get_db
from fastapi_arca.models import (
    Receipt,
    ReceiptEntry,
    Tax,
    Vat,
    PointOfSales,
    ReceiptType,
    ConceptType,
    DocumentType,
    CurrencyType,
    VatType,
    TaxType,
)
from fastapi_arca.schemas.receipt import ReceiptCreate, ReceiptResponse
from fastapi_arca.services.receipt_service import validate_receipt
from fastapi_arca.services.pdf_service import render_pdf

router = APIRouter(prefix="/receipts", tags=["Receipts"])


async def get_by_code(session, model, code):
    result = await session.execute(select(model).where(model.code == str(code)))
    obj = result.scalar_one_or_none()
    if not obj:
        raise HTTPException(
            status_code=400, detail=f"Invalid {model.__name__} code: {code}"
        )
    return obj


@router.post("/", response_model=ReceiptResponse)
async def create_receipt(receipt_in: ReceiptCreate, db: AsyncSession = Depends(get_db)):
    # Resolve related objects
    pos = (
        await db.execute(
            select(PointOfSales).where(
                PointOfSales.number == receipt_in.point_of_sales_number
            )
        )
    ).scalar_one_or_none()
    if not pos:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid POS number: {receipt_in.point_of_sales_number}",
        )

    receipt_type = await get_by_code(db, ReceiptType, receipt_in.receipt_type_code)
    concept = await get_by_code(db, ConceptType, receipt_in.concept_code)
    doc_type = await get_by_code(db, DocumentType, receipt_in.document_type_code)
    currency = await get_by_code(db, CurrencyType, receipt_in.currency_code)

    # Create Receipt
    receipt = Receipt(
        point_of_sales=pos,
        receipt_type=receipt_type,
        concept=concept,
        document_type=doc_type,
        document_number=receipt_in.document_number,
        currency=currency,
        currency_quote=receipt_in.currency_quote,
        issued_date=receipt_in.issued_date,
        total_amount=receipt_in.total_amount,
        net_untaxed=receipt_in.net_untaxed,
        net_taxed=receipt_in.net_taxed,
        exempt_amount=receipt_in.exempt_amount,
        service_start=receipt_in.service_start,
        service_end=receipt_in.service_end,
        expiration_date=receipt_in.expiration_date,
    )
    db.add(receipt)
    # Flush to get ID
    await db.flush()

    # Entries
    for entry_in in receipt_in.entries:
        vat_type = (
            await get_by_code(db, VatType, entry_in.vat_type_code)
            if entry_in.vat_type_code
            else None
        )

        entry = ReceiptEntry(
            receipt_id=receipt.id,
            description=entry_in.description,
            quantity=entry_in.quantity,
            unit_price=entry_in.unit_price,
            amount=entry_in.quantity * entry_in.unit_price,  # Calculated field
            vat_type=vat_type,
        )
        db.add(entry)

    # Taxes
    for tax_in in receipt_in.taxes:
        tax_type = await get_by_code(db, TaxType, tax_in.tax_type_code)
        tax = Tax(
            receipt_id=receipt.id,
            tax_type=tax_type,
            description=tax_in.description,
            base_amount=tax_in.base_amount,
            aliquot=tax_in.aliquot,
            amount=tax_in.amount,
        )
        db.add(tax)

    # Vats
    for vat_in in receipt_in.vats:
        vat_type = await get_by_code(db, VatType, vat_in.vat_type_code)
        vat = Vat(
            receipt_id=receipt.id,
            vat_type=vat_type,
            base_amount=vat_in.base_amount,
            amount=vat_in.amount,
        )
        db.add(vat)

    await db.commit()
    await db.refresh(receipt)

    # Validate with ARCA
    try:
        await validate_receipt(db, receipt.id)
    except Exception as e:
        # Validation failed, but receipt is saved (with number=None if logic holds).
        # We might want to return the error or the receipt with error status.
        # For now, 500 or 400.
        raise HTTPException(status_code=400, detail=str(e))

    await db.refresh(receipt)
    return receipt


@router.get("/{id}", response_model=ReceiptResponse)
async def get_receipt(id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Receipt)
        .options(selectinload(Receipt.validation))
        .where(Receipt.id == id)
    )
    receipt = result.scalar_one_or_none()
    if not receipt:
        raise HTTPException(status_code=404, detail="Receipt not found")
    return receipt


@router.get("/{id}/pdf")
async def get_receipt_pdf(id: int, db: AsyncSession = Depends(get_db)):
    # Need to load everything for PDF
    stmt = (
        select(Receipt)
        .options(
            selectinload(Receipt.point_of_sales).selectinload(PointOfSales.owner),
            selectinload(Receipt.receipt_type),
            selectinload(Receipt.document_type),
            selectinload(Receipt.validation),
            selectinload(Receipt.entries),
            selectinload(Receipt.currency),
        )
        .where(Receipt.id == id)
    )

    result = await db.execute(stmt)
    receipt = result.scalar_one_or_none()

    if not receipt:
        raise HTTPException(status_code=404, detail="Receipt not found")

    if not receipt.validation:
        raise HTTPException(
            status_code=400, detail="Receipt not validated, cannot generate PDF"
        )

    # Use run_in_threadpool for CPU-bound PDF generation
    pdf_bytes = await run_in_threadpool(render_pdf, receipt)

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename=receipt_{receipt.receipt_number}.pdf"
        },
    )
