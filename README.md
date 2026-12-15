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

## Uso remoto (conector personalizado en claude.ai)

    MCP_TRANSPORT=streamable-http HOST=0.0.0.0 PORT=8000 .venv/bin/python server.py

Expón `https://TU-DOMINIO/mcp` detrás de HTTPS y agrégalo en Configuración > Conectores.
Antes de publicarlo, protégelo con autenticación (proxy inverso con token): los datos son públicos
pero no conviene dejar el servicio abierto.

## Notas

- SAMAI: probado en vivo (usa `Jprocesos.ashx`, el mismo endpoint JSON del portal).
- Rama Judicial: usa la API del frontend (`https://consultaprocesos.ramajudicial.gov.co:448/api/v2`).
  Rutas tomadas del código del portal; **no se pudieron probar en vivo** porque el entorno de
  desarrollo bloqueaba el puerto 448. Pruébalo desde tu máquina o servidor.
- Son endpoints no documentados: pueden cambiar sin aviso. Respeta los límites del portal
  (no hagas consultas masivas).
