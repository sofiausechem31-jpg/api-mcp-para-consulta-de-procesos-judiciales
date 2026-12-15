"""Servidor MCP para consultar procesos judiciales colombianos.

Fuentes:
  - SAMAI (Consejo de Estado y jurisdicción contencioso administrativa)
  - Consulta de Procesos Nacional Unificada (Rama Judicial)

Ejecución:
  python server.py                      # stdio (Claude Desktop / Claude Code)
  MCP_TRANSPORT=streamable-http python server.py   # HTTP (conector remoto)
"""

from __future__ import annotations

import os
import re
from typing import Any

import httpx
from mcp.server.fastmcp import FastMCP

SAMAI_BASE = os.getenv(
    "SAMAI_BASE", "https://samai.consejodeestado.gov.co/Vistas/Casos/Jprocesos.ashx"
)
# La API de la Rama Judicial se publica en el puerto 448.
RAMA_BASE = os.getenv(
    "RAMA_BASE", "https://consultaprocesos.ramajudicial.gov.co:448/api/v2"
)
TIMEOUT = float(os.getenv("HTTP_TIMEOUT", "40"))
HEADERS = {
    "Accept": "application/json",
    "User-Agent": "Mozilla/5.0 (compatible; mcp-procesos-judiciales/1.0)",
}

mcp = FastMCP(
    "procesos-judiciales-colombia",
    host=os.getenv("HOST", "127.0.0.1"),
    port=int(os.getenv("PORT", "8000")),
)


def _radicado(valor: str) -> str:
    """Deja solo dígitos (los radicados llevan 23 dígitos, con o sin guiones)."""
    limpio = re.sub(r"\D", "", valor or "")
    if not limpio:
        raise ValueError("Radicado vacío o sin dígitos.")
    return limpio


async def _get(base: str, path: str, params: dict[str, Any] | None = None) -> Any:
    url = f"{base}/{path.lstrip('/')}"
    try:
        async with httpx.AsyncClient(timeout=TIMEOUT, headers=HEADERS, follow_redirects=True) as c:
            r = await c.get(url, params=params)
            r.raise_for_status()
            return r.json()
    except httpx.HTTPStatusError as e:
        raise RuntimeError(f"HTTP {e.response.status_code} en {url}: {e.response.text[:300]}") from e
    except httpx.HTTPError as e:
        raise RuntimeError(
            f"No se pudo conectar a {url} ({type(e).__name__}: {e}). "
            "Verifica que tu red permita el host y el puerto (la Rama usa :448)."
        ) from e


async def _samai_post(path: str, body: dict[str, Any]) -> Any:
    async with httpx.AsyncClient(timeout=TIMEOUT, headers=HEADERS) as c:
        r = await c.post(f"{SAMAI_BASE}/{path}", json=body)
        r.raise_for_status()
        data = r.json()
    if not data.get("ok", True):
        err = data.get("error", {})
        raise RuntimeError(f"SAMAI: {err.get('message') or err}")
    return data["data"]


# ---------------------------------------------------------------- SAMAI

@mcp.tool()
async def samai_listar_corporaciones() -> list[dict]:
    """Lista las corporaciones de SAMAI (Consejo de Estado, tribunales y juzgados
    administrativos) con su código de 7 dígitos, necesario para buscar."""
    data = await _get(SAMAI_BASE, "corporaciones")
    return data["data"]


@mcp.tool()
async def samai_buscar_procesos(
    criterio: str,
    tipo_busqueda: str = "radicado",
    corporacion: str = "1100103",
    frase_exacta: bool = False,
    estado: str = "",
    tipo_parte: str = "",
    fecha_desde: str = "",
    fecha_hasta: str = "",
    pagina: int = 1,
    tamano_pagina: int = 10,
) -> dict:
    """Busca procesos en SAMAI.

    Args:
        criterio: número de radicado (con o sin guiones), clase de proceso o nombre de parte.
        tipo_busqueda: 'radicado', 'clase' o 'parte'.
        corporacion: código de corporación (ver samai_listar_corporaciones). 1100103 = Consejo de Estado.
        frase_exacta: coincidencia exacta del criterio.
        estado: filtro de estado (vacío = todos).
        tipo_parte: 'demandante' / 'demandado' u otro valor del portal, cuando tipo_busqueda='parte'.
        fecha_desde / fecha_hasta: AAAA-MM-DD.
        pagina, tamano_pagina: paginación.
    """
    if tipo_busqueda not in {"radicado", "clase", "parte"}:
        raise ValueError("tipo_busqueda debe ser 'radicado', 'clase' o 'parte'.")
    if tipo_busqueda == "radicado":
        criterio = _radicado(criterio)
    data = await _samai_post(
        "buscar",
        {
            "tipoBusqueda": tipo_busqueda,
            "criterio": criterio,
            "fraseExacta": frase_exacta,
            "ambito": "corporacion",
            "corporacion": corporacion,
            "seccion": "",
            "ponente": "",
            "fechaDesde": fecha_desde,
            "fechaHasta": fecha_hasta,
            "estado": estado,
            "tipoParte": tipo_parte,
            "pagina": pagina,
            "tamanoPagina": tamano_pagina,
        },
    )
    base = "https://samai.consejodeestado.gov.co"
    for it in data.get("items", []):
        if it.get("urlDetalle"):
            it["urlDetalle"] = base + it["urlDetalle"]
    return data


# ---------------------------------------------------------------- Rama Judicial

@mcp.tool()
async def rama_consultar_radicado(
    radicado: str, solo_activos: bool = False, pagina: int = 1
) -> Any:
    """Consulta procesos por número de radicación (23 dígitos) en la Consulta de
    Procesos Nacional Unificada de la Rama Judicial."""
    return await _get(
        RAMA_BASE,
        "Procesos/Consulta/NumeroRadicacion",
        {
            "numero": _radicado(radicado),
            "SoloActivos": str(solo_activos).lower(),
            "pagina": pagina,
        },
    )


@mcp.tool()
async def rama_detalle_proceso(id_proceso: int) -> Any:
    """Detalle de un proceso de la Rama Judicial. Usa el `idProceso` devuelto por
    rama_consultar_radicado."""
    return await _get(RAMA_BASE, f"Proceso/Detalle/{id_proceso}")


@mcp.tool()
async def rama_actuaciones_proceso(id_proceso: int, pagina: int = 1) -> Any:
    """Actuaciones (historial) de un proceso de la Rama Judicial por `idProceso`."""
    return await _get(
        RAMA_BASE, f"Proceso/Actuaciones/{id_proceso}", {"pagina": pagina}
    )


@mcp.tool()
async def rama_sujetos_proceso(id_proceso: int, pagina: int = 1) -> Any:
    """Sujetos procesales (demandante, demandado, etc.) de un proceso por `idProceso`."""
    return await _get(RAMA_BASE, f"Proceso/Sujetos/{id_proceso}", {"pagina": pagina})


def _app_http():
    """App ASGI (streamable-http) protegida con token Bearer y /health."""
    from starlette.responses import JSONResponse, PlainTextResponse
    from starlette.routing import Route

    token = os.getenv("MCP_AUTH_TOKEN", "")
    if not token:
        raise SystemExit("Define MCP_AUTH_TOKEN para exponer el servidor por HTTP.")
    app = mcp.streamable_http_app()
    app.router.routes.insert(0, Route("/health", lambda r: PlainTextResponse("ok")))

    import hmac

    from starlette.middleware.base import BaseHTTPMiddleware

    class Auth(BaseHTTPMiddleware):
        async def dispatch(self, request, call_next):
            if request.url.path == "/health":
                return await call_next(request)
            sent = request.headers.get("authorization", "")
            alt = request.query_params.get("token", "")
            if not (
                hmac.compare_digest(sent, f"Bearer {token}")
                or hmac.compare_digest(alt, token)
            ):
                return JSONResponse({"error": "unauthorized"}, status_code=401)
            return await call_next(request)

    app.add_middleware(Auth)
    return app


if __name__ == "__main__":
    transport = os.getenv("MCP_TRANSPORT", "stdio")
    if transport == "streamable-http":
        import uvicorn

        uvicorn.run(
            _app_http(),
            host=os.getenv("HOST", "0.0.0.0"),
            port=int(os.getenv("PORT", "8000")),
        )
    else:
        mcp.run(transport=transport)
