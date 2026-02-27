from typing import IO
from jinja2 import Environment, PackageLoader, select_autoescape
import base64
import qrcode
from io import BytesIO
from weasyprint import HTML
from fastapi_arca.models.receipt import Receipt
from fastapi_arca.models.taxpayer import TaxPayer

env = Environment(loader=PackageLoader("fastapi_arca"), autoescape=select_autoescape())


def get_qrcode_data(receipt: Receipt) -> dict:
    return {
        "ver": 1,
        "fecha": receipt.issued_date.strftime("%Y-%m-%d"),
        "cuit": receipt.point_of_sales.owner.cuit,
        "ptoVta": receipt.point_of_sales.number,
        "tipoCmp": int(receipt.receipt_type.code),
        "nroCmp": receipt.receipt_number,
        "importe": float(receipt.total_amount),
        "moneda": receipt.currency.code,
        "ctz": float(receipt.currency_quote),
        "tipoDocRec": int(receipt.document_type.code),
        "nroDocRec": receipt.document_number,
        "tipoCodAut": "E",  # TODO: CAEA support
        "codAut": int(receipt.validation.cae),
    }


def get_qrcode(receipt: Receipt) -> str:
    # URL format: https://www.afip.gob.ar/fe/qr/?p=<base64_json>
    import json

    data = get_qrcode_data(receipt)
    json_data = json.dumps(data)
    encoded_json = base64.b64encode(json_data.encode()).decode()
    url = f"https://www.afip.gob.ar/fe/qr/?p={encoded_json}"

    qr = qrcode.QRCode(version=1, border=4)
    qr.add_data(url)
    qr.make()
    img = qr.make_image()

    buffer = BytesIO()
    img.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode()


def render_pdf(receipt: Receipt) -> bytes:
    # Select template based on receipt type/pos
    # Default template for now
    template = env.get_template("receipts/code_6.html")  # Generic invoice

    # Context
    # We need to replicate what the template expects
    # In Django it was 'pdf' object (ReceiptPDF model) which had precomputed fields.
    # Here we might pass 'receipt' and computed fields.

    # Let's assume we pass 'receipt', 'taxpayer', 'qrcode'.

    context = {
        "receipt": receipt,
        "taxpayer": receipt.point_of_sales.owner,
        "qrcode": get_qrcode(receipt),
        # Helper for entries pagination if needed?
        # For MVP, just list all entries.
        "entries": receipt.entries,
    }

    html_content = template.render(**context)

    # WeasyPrint
    pdf_bytes = HTML(string=html_content).write_pdf()
    return pdf_bytes
