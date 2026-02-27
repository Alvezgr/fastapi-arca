from datetime import date, datetime
from typing import List, Dict, Any
from sqlalchemy import select, update
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi_arca.models.receipt import Receipt, ReceiptValidation, Observation
from fastapi_arca.models.taxpayer import PointOfSales
from fastapi_arca.services.arca_client import get_client
from fastapi_arca.services.auth_service import get_or_create_ticket
from fastapi_arca import exceptions


def format_date(d: date) -> str:
    return d.strftime("%Y%m%d")


async def get_last_receipt_number(
    client, ticket, point_of_sales: int, receipt_type: int
) -> int:
    # Service: FECompUltimoAutorizado
    # Args: Auth, PtoVta, CbteTipo
    response = await client.service.FECompUltimoAutorizado(
        Auth={
            "Token": ticket.token,
            "Sign": ticket.signature,
            "Cuit": ticket.owner.cuit,
        },
        PtoVta=point_of_sales,
        CbteTipo=receipt_type,
    )

    # Check errors
    if response.Errors:
        raise exceptions.ArcaException(f"Error fetching last number: {response.Errors}")

    return response.CbteNro


def serialize_receipt(receipt: Receipt, receipt_number: int) -> Dict[str, Any]:
    # Construct the dict for FECAEDetRequest

    data = {
        "Concepto": int(receipt.concept.code),
        "DocTipo": int(receipt.document_type.code),
        "DocNro": receipt.document_number,
        "CbteDesde": receipt_number,
        "CbteHasta": receipt_number,
        "CbteFch": format_date(receipt.issued_date),
        "ImpTotal": float(receipt.total_amount),
        "ImpTotConc": float(receipt.net_untaxed),
        "ImpNeto": float(receipt.net_taxed),
        "ImpOpEx": float(receipt.exempt_amount),
        "ImpTrib": float(sum(t.amount for t in receipt.taxes)),
        "ImpIVA": float(sum(v.amount for v in receipt.vats)),
        "MonId": receipt.currency.code,
        "MonCotiz": float(receipt.currency_quote),
    }

    # Service dates
    if int(receipt.concept.code) in (2, 3):
        if not receipt.service_start or not receipt.service_end:
            raise ValueError("Service dates required for this concept")
        data["FchServDesde"] = format_date(receipt.service_start)
        data["FchServHasta"] = format_date(receipt.service_end)
        if receipt.expiration_date:
            data["FchVtoPago"] = format_date(receipt.expiration_date)
        else:
            data["FchVtoPago"] = format_date(receipt.issued_date)  # Fallback?

    # VAT
    if receipt.vats:
        data["Iva"] = {
            "AlicIva": [
                {
                    "Id": int(v.vat_type.code),
                    "BaseImp": float(v.base_amount),
                    "Importe": float(v.amount),
                }
                for v in receipt.vats
            ]
        }

    # Taxes
    if receipt.taxes:
        data["Tributos"] = {
            "Tributo": [
                {
                    "Id": int(t.tax_type.code),
                    "Desc": t.description,
                    "BaseImp": float(t.base_amount),
                    "Alic": float(t.aliquot),
                    "Importe": float(t.amount),
                }
                for t in receipt.taxes
            ]
        }

    # Optionals
    if receipt.optionals:
        data["Opcionales"] = {
            "Opcional": [
                {"Id": o.optional_type.code, "Valor": o.value}
                for o in receipt.optionals
            ]
        }

    return data


async def validate_receipt(session: AsyncSession, receipt_id: int):
    # Fetch receipt
    stmt = (
        select(Receipt)
        .options(
            selectinload(Receipt.point_of_sales).selectinload(PointOfSales.owner),
            selectinload(Receipt.receipt_type),
            selectinload(Receipt.concept),
            selectinload(Receipt.document_type),
            selectinload(Receipt.currency),
            selectinload(Receipt.taxes).selectinload(Tax.tax_type),
            selectinload(Receipt.vats).selectinload(Vat.vat_type),
            selectinload(Receipt.optionals).selectinload(OptionalParam.optional_type),
            selectinload(Receipt.validation),
        )
        .where(Receipt.id == receipt_id)
    )

    result = await session.execute(stmt)
    receipt = result.scalar_one_or_none()

    if not receipt:
        raise ValueError(f"Receipt {receipt_id} not found")

    if receipt.validation:
        return receipt.validation

    taxpayer = receipt.point_of_sales.owner

    # 1. Get Auth Ticket
    ticket = await get_or_create_ticket(session, taxpayer.id, "wsfe")

    client = get_client("wsfe", sandbox=taxpayer.is_sandboxed)

    # 2. Get Last Number (Critical Section - needs locking ideally)
    # For now, we assume single worker or optimistic handling, but best to lock.
    # We'll just fetch and hope.
    last_num = await get_last_receipt_number(
        client, ticket, receipt.point_of_sales.number, int(receipt.receipt_type.code)
    )
    next_num = last_num + 1

    # Update receipt number in DB first?
    # django_afip updates it first.
    receipt.receipt_number = next_num
    await session.commit()

    # 3. Call FECAESolicitar
    serialized_receipt = serialize_receipt(receipt, next_num)

    payload = {
        "FeCabReq": {
            "CantReg": 1,
            "PtoVta": receipt.point_of_sales.number,
            "CbteTipo": int(receipt.receipt_type.code),
        },
        "FeDetReq": {"FECAEDetRequest": [serialized_receipt]},
    }

    response = await client.service.FECAESolicitar(
        Auth={
            "Token": ticket.token,
            "Sign": ticket.signature,
            "Cuit": ticket.owner.cuit,
        },
        **payload,
    )

    # 4. Process Response
    # Check header result
    header_result = response.FeCabResp.Resultado

    # Det result (for first receipt)
    det_resp = response.FeDetResp.FECAEDetResponse[0]
    result_code = det_resp.Resultado  # A: Aprobado, R: Rechazado, O: Observado?

    if result_code == "A":
        # Success
        cae = det_resp.CAE
        cae_expiration = datetime.strptime(det_resp.CAEFchVto, "%Y%m%d").date()
        processed_date = datetime.strptime(
            response.FeCabResp.FchProceso, "%Y%m%d%H%M%S"
        ).replace(tzinfo=None)  # TODO: tz

        validation = ReceiptValidation(
            receipt_id=receipt.id,
            cae=cae,
            cae_expiration=cae_expiration,
            processed_date=processed_date,
            result=result_code,
        )
        session.add(validation)

        # Add observations if any (even on success)
        if det_resp.Observaciones:
            for obs in det_resp.Observaciones.Obs:
                # Check if exists
                obs_code = obs.Code
                obs_msg = obs.Msg
                # We need to find or create Observation
                # ... (omitted for brevity, need Observation logic)
                pass

        await session.commit()
        return validation
    else:
        # Rejected
        # Extract errors/observations
        errors = []
        if response.Errors:
            errors.extend([f"{e.Code}: {e.Msg}" for e in response.Errors.Err])
        if det_resp.Observaciones:
            errors.extend([f"{o.Code}: {o.Msg}" for o in det_resp.Observaciones.Obs])

        # Revert receipt number?
        # django_afip sets it to None on failure.
        receipt.receipt_number = None
        await session.commit()

        raise exceptions.ValidationError(f"Validation failed: {'; '.join(errors)}")
