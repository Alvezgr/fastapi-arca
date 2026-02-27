from functools import lru_cache
import ssl
from typing import Dict
import httpx
from zeep import AsyncClient
from zeep.transports import AsyncTransport
from zeep.cache import SqliteCache
from fastapi_arca.config import get_settings

settings = get_settings()

WSDLS = {
    "production": {
        "wsaa": "https://wsaa.afip.gov.ar/ws/services/LoginCms?wsdl",
        "wsfe": "https://servicios1.afip.gov.ar/wsfev1/service.asmx?WSDL",
        "ws_sr_constancia_inscripcion": "https://aws.afip.gov.ar/sr-padron/webservices/personaServiceA5?WSDL",
        "ws_sr_padron_a13": "https://aws.afip.gov.ar/sr-padron/webservices/personaServiceA13?WSDL",
    },
    "sandbox": {
        "wsaa": "https://wsaahomo.afip.gov.ar/ws/services/LoginCms?wsdl",
        "wsfe": "https://wswhomo.afip.gov.ar/wsfev1/service.asmx?WSDL",
        "ws_sr_constancia_inscripcion": "https://awshomo.afip.gov.ar/sr-padron/webservices/personaServiceA5?WSDL",
        "ws_sr_padron_a13": "https://awshomo.afip.gov.ar/sr-padron/webservices/personaServiceA13?WSDL",
    },
}


def create_ssl_context():
    # AFIP requires specific ciphers
    context = ssl.create_default_context()
    context.set_ciphers("AES128-SHA")
    # In production, you might want to verify certs, but usually AFIP fails with default verification
    # logic in Python so sometimes we need adjustments.
    # The original code used create_urllib3_context(ciphers="AES128-SHA") and load_default_certs().
    # httpx uses ssl.SSLContext.
    return context


@lru_cache(maxsize=32)
def get_client(service_name: str, sandbox: bool = False) -> AsyncClient:
    environment = "sandbox" if sandbox else "production"
    key = service_name.lower()

    if key not in WSDLS[environment]:
        raise ValueError(f"Unknown service name: {service_name}")

    wsdl_url = WSDLS[environment][key]

    # Configure HTTPX client with custom SSL context
    ssl_context = create_ssl_context()

    # We use a custom transport
    # Note: verify=ssl_context can be passed to httpx.AsyncClient if we want strict verification
    # but often we need to relax it or just set ciphers.
    # httpx.AsyncClient(verify=ssl_context)

    client = httpx.AsyncClient(verify=ssl_context)
    transport = AsyncTransport(
        client=client, cache=SqliteCache(path="zeep_cache.db", timeout=86400)
    )

    return AsyncClient(wsdl_url, transport=transport)
