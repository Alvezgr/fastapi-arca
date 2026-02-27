import pytest
from tests.helpers import create_taxpayer, create_pos, create_receipt, create_validation
from fastapi_arca.services.pdf_service import get_qrcode_data, render_pdf


@pytest.mark.asyncio
async def test_qrcode_data(db_session):
    tp = await create_taxpayer(db_session, cuit=20329642330)
    pos = await create_pos(db_session, tp)
    receipt = await create_receipt(db_session, pos, receipt_number=3)
    await create_validation(db_session, receipt)

    data = get_qrcode_data(receipt)
    assert data["cuit"] == 20329642330
    assert data["ptoVta"] == 1
    assert data["nroCmp"] == 3
    assert data["codAut"] == 67190616790549
    assert data["ver"] == 1


@pytest.mark.asyncio
async def test_pdf_generation(db_session):
    tp = await create_taxpayer(db_session)
    pos = await create_pos(db_session, tp)
    receipt = await create_receipt(db_session, pos, receipt_number=3)
    await create_validation(db_session, receipt)

    pdf_bytes = render_pdf(receipt)
    assert pdf_bytes.startswith(b"%PDF")
