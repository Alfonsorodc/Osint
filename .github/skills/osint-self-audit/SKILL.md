---
name: osint-self-audit
description: Crear o ampliar una demo OSINT de autoauditoría de huella digital (dorks de Google/Bing y consulta de filtraciones con HIBP y XposedOrNot) que se ejecuta siempre en GitHub Codespaces. Úsala cuando se pida replicar, mantener o añadir funciones a esta demo.
---

# OSINT autoauditoría · guía general

Genera tú el código; esta skill solo fija el objetivo, los límites y las convenciones.
Idioma de la interfaz, README y mensajes de error: **español**. Mantén todo simple.

## Objetivo

Una web local mínima para que una persona revise **su propia** huella pública:

1. **Dorks sin API:** a partir de nombre (+ contexto opcional) genera consultas
   para web, LinkedIn (`site:linkedin.com/in/` y `/posts/`) y documentos
   (`filetype:` pdf, doc, docx, pptx), con enlaces a Google y Bing. No hace
   peticiones externas; el usuario abre los enlaces.
2. **Filtraciones con API:** lista de brechas con fecha, nº de registros,
   categorías de datos y, por cada una, enlaces a su ficha y a búsquedas
   Google/Bing sobre la brecha. Nunca muestra ni busca datos filtrados.

## Entorno: siempre Codespaces

- Todo se desarrolla, ejecuta y prueba **dentro del Codespace**. No des instrucciones
  para ejecutar en local, ni `gh codespace ports forward`, ni túneles.
- El servidor escucha solo en `127.0.0.1` (puerto 8000 por defecto, `--port` opcional).
- Acepta únicamente los hosts `localhost`, `127.0.0.1` y la URL reenviada del propio
  Codespace: `https://$CODESPACE_NAME-<puerto>.$GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN`,
  solo si `CODESPACES=true`. Valida también la cabecera `Origin`. Cualquier otro host → 403.
- El puerto debe quedar en visibilidad **Privada**; nunca públicas (no hay login propio).

### Obligatorio al terminar de crear la demo

Cuando acabes de generar el código, **ejecútalo tú en la terminal del Codespace** y
entrega la URL al usuario. No des el trabajo por terminado sin hacerlo:

1. Ejecuta las pruebas y `node --check static/app.js`; corrige lo que falle.
2. Arranca el servidor en segundo plano: `python3 server.py > /tmp/server.log 2>&1 &`
3. Verifica que responde con el host reenviado (debe dar 200 y un host ajeno 403):
   `curl -s -o /dev/null -w "%{http_code}\n" -H "Host: ${CODESPACE_NAME}-8000.${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN}" localhost:8000/`
4. Comprueba que el puerto está en **Privada** con `gh codespace ports`.
5. Entrega al usuario la URL
   `https://${CODESPACE_NAME}-8000.${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN}`
   y explícale cómo probar cada panel.
6. Incluye estos mismos comandos, tal cual, en el README del proyecto (sección
   «Ejecutar en Codespaces (terminal)»).

## Stack y estructura

- Python 3.10+ **solo biblioteca estándar** (`http.server`, `urllib`, `unittest`); sin
  frameworks ni dependencias. Frontend en HTML/CSS/JS sin librerías, en `static/`.
- Un módulo por responsabilidad: generación de dorks, servidor HTTP, un módulo por
  proveedor de filtraciones, y `tests/`. Rutas POST JSON: `/api/investigate` (dorks) y
  `/api/breaches` (filtraciones), mediante una tabla ruta→función.

## Fuentes de filtraciones (hechos verificados)

| Tipo | Fuente | Coste | Clave |
| --- | --- | --- | --- |
| Correo | XposedOrNot `breach-analytics` | Gratis (≈25/hora, 100/día por IP) | No |
| Correo | HIBP `breachedaccount` | De pago | `HIBP_API_KEY` |
| Dominio / nombre de brecha | HIBP catálogo `breaches` | Gratis | No |

- Teléfono y nombre de persona **no están soportados** por ninguna fuente fiable:
  recházalos con un mensaje claro, no los simules.
- Resultado vacío o 404 = «sin brechas conocidas», nunca «seguro». Dilo en las limitaciones.
- Mapea errores: 401 clave inválida, 429 límite (incluye `Retry-After`), resto → 502.

## Privacidad y seguridad (obligatorio)

- Consentimiento explícito (casilla) en cada búsqueda: «es mi dato o tengo consentimiento».
- No persistir nada (ni nombres, correos ni resultados) en disco ni en el navegador;
  no registrar correos ni claves en logs (loguear solo método y ruta).
- Claves solo por variable de entorno en el servidor; nunca en código, respuestas,
  repositorio ni frontend. `.env` en `.gitignore`.
- Sin scraping, sin acceso autenticado a LinkedIn, sin saltar CAPTCHAs, sin descargar
  documentos ni buscar contenido filtrado.
- Cabeceras en todas las respuestas: CSP estricta (`default-src 'self'`,
  `frame-ancestors 'none'`), `Cache-Control: no-store`, `nosniff`, `Referrer-Policy: no-referrer`.
- Validar entrada (longitudes, caracteres de control, formato de correo/dominio),
  `Content-Type: application/json`, cuerpo ≤ 8192 bytes, timeouts, y una petición
  concurrente como máximo (429 si hay otra).
- Frontend: construir el DOM con `textContent`, nunca `innerHTML`; abrir solo URLs
  `http(s)` con `rel="noopener noreferrer"`; ignorar URLs de terceros con otro esquema.

## Calidad

- Pruebas con `unittest` y `urlopen` simulado: nunca red real ni claves reales en tests.
  Cubre validación, errores HTTP, ausencia de clave, hosts permitidos/denegados.
- Validación antes de dar por terminado: `python3 -m unittest discover -s tests -v`
  y `node --check static/app.js`; después, ejecutar el servidor como se indica arriba.
- README en español: qué hace, cómo ejecutar **en Codespaces**, costes/límites de cada
  fuente, privacidad. Commits pequeños y push a `main`.

## Cómo añadir un proveedor o función nueva

1. Confirma en la documentación oficial que es gratis o de pago, sus límites y sus términos.
2. Crea un módulo propio que devuelva el mismo formato de resultado común
   (título, fecha, registros, categorías de datos, URL de información opcional, enlaces de búsqueda).
3. Regístralo como nuevo `type` en la validación y en el selector de la interfaz, indicando
   «gratis» o «requiere clave» en la etiqueta.
4. Añade pruebas, actualiza README y esta tabla de fuentes, y mantén simple lo existente.
