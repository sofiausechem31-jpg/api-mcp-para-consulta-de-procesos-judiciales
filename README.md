# MCP Procesos Judiciales (SAMAI + Rama Judicial)

Servidor MCP con 6 herramientas:

| Herramienta | Fuente | Qué hace |
|---|---|---|
| `samai_listar_corporaciones` | SAMAI | Códigos de corporación (Consejo de Estado, tribunales, juzgados) |
| `samai_buscar_procesos` | SAMAI | Busca por radicado, clase o parte |
| `rama_consultar_radicado` | Rama Judicial | Procesos por radicado de 23 dígitos |
| `rama_detalle_proceso` | Rama Judicial | Detalle por `idProceso` |
| `rama_actuaciones_proceso` | Rama Judicial | Actuaciones por `idProceso` |
| `rama_sujetos_proceso` | Rama Judicial | Sujetos procesales por `idProceso` |

## Instalación

    python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

## Uso local (Claude Desktop / Claude Code)

Claude Code:

    claude mcp add procesos -- /RUTA/.venv/bin/python /RUTA/server.py

Claude Desktop (`claude_desktop_config.json`):

    {"mcpServers": {"procesos": {"command": "/RUTA/.venv/bin/python", "args": ["/RUTA/server.py"]}}}

## Despliegue en la nube

El servidor HTTP exige `MCP_AUTH_TOKEN` (token Bearer) y expone `/health` sin autenticación.

**Render (Blueprint):** en render.com, New > Blueprint, elige este repositorio. `render.yaml` crea el servicio
con un `MCP_AUTH_TOKEN` generado; cópialo desde Environment.

**Cualquier proveedor con Docker (Fly.io, Railway, Cloud Run, VPS):**

    docker build -t mcp-procesos .
    docker run -p 8000:8000 -e MCP_AUTH_TOKEN=UN_TOKEN_LARGO mcp-procesos

Endpoint MCP: `https://TU-SERVICIO/mcp`. En claude.ai: Configuración > Conectores > Agregar conector
personalizado, URL `https://TU-SERVICIO/mcp?token=UN_TOKEN_LARGO` (o cabecera `Authorization: Bearer ...`
en clientes que la soporten).

Elige una región/proveedor desde donde el puerto 448 de la Rama sea alcanzable; algunos portales
rechazan IPs de fuera de Colombia.

## Notas

- SAMAI: probado en vivo (usa `Jprocesos.ashx`, el mismo endpoint JSON del portal).
- Rama Judicial: usa la API del frontend (`https://consultaprocesos.ramajudicial.gov.co:448/api/v2`).
  Rutas tomadas del código del portal; **no se pudieron probar en vivo** porque el entorno de
  desarrollo bloqueaba el puerto 448. Pruébalo desde tu máquina o servidor.
- Son endpoints no documentados: pueden cambiar sin aviso. Respeta los límites del portal
  (no hagas consultas masivas).
