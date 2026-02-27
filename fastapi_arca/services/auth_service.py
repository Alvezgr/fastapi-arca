from datetime import datetime, timedelta, timezone
import base64
import random
from lxml import etree
from lxml.builder import E
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi_arca.models.auth import AuthTicket
from fastapi_arca.models.taxpayer import TaxPayer
from fastapi_arca.services.arca_client import get_client
from fastapi_arca.services.crypto import create_embeded_pkcs7_signature
from fastapi_arca.services.storage_service import get_storage
from fastapi_arca import exceptions


def serialize_datetime_afip(dt: datetime) -> str:
    # AFIP expects ISO-like format but often specific about timezone or lack thereof
    # Usually: YYYY-MM-DDTHH:MM:SS-00:00
    # Or just YYYY-MM-DDTHH:MM:SS
    # Let's stick to what django-afip did: "%Y-%m-%dT%H:%M:%S-00:00" (hardcoded -00:00)
    return dt.strftime("%Y-%m-%dT%H:%M:%S-00:00")


def create_ticket_request_xml(
    unique_id: int, generated: datetime, expires: datetime, service: str
) -> bytes:
    request_xml = E.loginTicketRequest(
        {"version": "1.0"},
        E.header(
            E.uniqueId(str(unique_id)),
            E.generationTime(serialize_datetime_afip(generated)),
            E.expirationTime(serialize_datetime_afip(expires)),
        ),
        E.service(service),
    )
    return etree.tostring(request_xml, pretty_print=True)


def sign_request(request_xml: bytes, cert_data: bytes, key_data: bytes) -> bytes:
    return create_embeded_pkcs7_signature(request_xml, cert_data, key_data)


async def get_or_create_ticket(
    session: AsyncSession, taxpayer_id: int, service: str
) -> AuthTicket:
    # Check for existing valid ticket
    # Ensure timezone awareness for comparison
    now = datetime.now(timezone.utc)

    stmt = (
        select(AuthTicket)
        .where(
            AuthTicket.owner_id == taxpayer_id,
            AuthTicket.service == service,
            AuthTicket.expires > now,
        )
        .order_by(AuthTicket.expires.desc())
    )

    result = await session.execute(stmt)
    ticket = result.scalar_one_or_none()

    if ticket:
        return ticket

    # Fetch taxpayer
    taxpayer = await session.get(TaxPayer, taxpayer_id)
    if not taxpayer:
        raise ValueError(f"Taxpayer {taxpayer_id} not found")

    if not taxpayer.certificate_path or not taxpayer.key_path:
        raise ValueError("Taxpayer does not have certificate or key")

    # Read key and cert using storage service
    storage = get_storage()
    cert_data = await storage.read(taxpayer.certificate_path)
    key_data = await storage.read(taxpayer.key_path)

    # Generate ticket data
    unique_id = random.randint(0, 2147483647)
    # Expiration 12 hours from now
    expires = now + timedelta(hours=12)

    request_xml = create_ticket_request_xml(unique_id, now, expires, service)
    signed_request = sign_request(request_xml, cert_data, key_data)
    encoded_request = base64.b64encode(signed_request).decode()

    # Call LoginCMS
    client = get_client("wsaa", sandbox=taxpayer.is_sandboxed)

    try:
        # zeep AsyncClient call
        # wsaa WSDL usually has 'loginCms' method (camelCase)
        # Note: zeep methods are often dynamically generated attributes.
        response_xml_str = await client.service.loginCms(encoded_request)
    except Exception as e:
        # Handle known AFIP errors or zeep Faults
        raise exceptions.AuthenticationError(f"LoginCMS failed: {str(e)}") from e

    # Parse response
    # The response is a string containing XML.
    try:
        response_xml = etree.fromstring(response_xml_str.encode("utf-8"))
    except Exception as e:
        raise exceptions.AuthenticationError("Failed to parse LoginCMS response") from e

    TOKEN_XPATH = "/loginTicketResponse/credentials/token"
    SIGN_XPATH = "/loginTicketResponse/credentials/sign"

    try:
        token = response_xml.xpath(TOKEN_XPATH)[0].text
        signature = response_xml.xpath(SIGN_XPATH)[0].text
    except IndexError:
        raise exceptions.AuthenticationError(
            "LoginCMS response missing token or signature"
        )

    # Save to DB
    new_ticket = AuthTicket(
        owner_id=taxpayer.id,
        unique_id=unique_id,
        generated=now,
        expires=expires,
        service=service,
        token=token,
        signature=signature,
    )
    session.add(new_ticket)
    await session.commit()
    await session.refresh(new_ticket)

    return new_ticket
