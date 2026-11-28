# OSINT · Dorks sin API + HIBP opcional

Demo local en Python con interfaz web en español, sin claves, suscripciones
ni dependencias externas. Genera un **plan de búsqueda manual**, no un informe
de resultados recopilados ni una biografía generada por IA.

## Qué hace esta demo

Sirve para una **autoauditoría de huella digital**: te muestra qué podría
encontrar un tercero sobre ti con búsquedas públicas. No busca nada por sí
misma; prepara las consultas para que las ejecutes tú.

1. Validas nombre (y contexto opcional) y confirmas consentimiento.
2. Genera 7 consultas ("dorks") en 3 categorías: web general, LinkedIn
   (`site:linkedin.com/in/` y `/posts/`) y documentos (`filetype:` pdf, doc,
   docx, pptx).
3. Cada consulta se convierte en un enlace de Google y otro de Bing.
4. Para filtraciones de datos te dirige a Have I Been Pwned; el correo se
   escribe solo en esa web, nunca en esta aplicación.

Estructura:

| Archivo | Función |
| --- | --- |
| [osint_agent.py](osint_agent.py) | Validación de entrada y generación del plan de consultas (sin red). |
| [server.py](server.py) | Servidor HTTP local (solo loopback) con cabeceras de seguridad y API `POST /api/investigate`. |
| [static/](static) | Interfaz web (HTML, CSS y JS sin dependencias). |
| [tests/](tests) | Pruebas de dorks, codificación de enlaces y rutas HTTP. |

## Opción 2: filtraciones con la API de HIBP

Segundo panel de la interfaz (`POST /api/breaches`, módulo [hibp.py](hibp.py)).
**Este panel sí hace peticiones a HIBP o a XposedOrNot ([xon.py](xon.py))**; el de dorks no.

| Tipo | Coste | Clave |
| --- | --- | --- |
| Correo (XposedOrNot) | **Gratis** | No |
| Correo (HIBP) | De pago | `HIBP_API_KEY` |
| Dominio | Gratis (catálogo público) | No |
| Nombre de brecha | Gratis (catálogo público) | No |

- XposedOrNot es gratis y sin clave, con límites por IP (25 consultas/hora,
  100/día). Incluye enlace a la noticia de cada brecha cuando existe.
- Teléfono y nombre de persona **no existen en HIBP**; la API los rechaza.
- Para correos: `export HIBP_API_KEY=...` y reinicia. La clave solo se lee en el
  servidor, nunca se devuelve ni se guarda; el correo no se registra en logs.
- Devuelve la lista de brechas (fecha, cuentas, categorías de datos) y, para
  cada una, enlaces a su ficha en HIBP y a búsquedas de Google/Bing sobre esa
  brecha. No busca ni muestra datos filtrados.

## Ejecutar

Requiere Python 3.10 o superior:

```bash
python3 server.py
```

Abre <http://127.0.0.1:8000>. Para otro puerto: `python3 server.py --port 8001`.
La aplicación escucha solo en loopback y acepta `localhost`, `127.0.0.1` y,
dentro de Codespaces, la URL reenviada de **tu propio** Codespace
(`https://<codespace>-<puerto>.app.github.dev`). Abre el puerto desde la
pestaña **Puertos** (clic derecho en el puerto > *Abrir en el navegador*) y
déjalo en visibilidad **Privada**: no lo hagas público, la app no incorpora
autenticación propia y usa el acceso de GitHub del puerto privado.

No configures claves: las antiguas variables de Brave/HIBP ya no se utilizan.
Si el servidor anterior sigue abierto, detenlo con Ctrl+C y arráncalo de nuevo.

## Uso

1. Introduce tu nombre completo y confirma autoauditoría o consentimiento.
2. Opcionalmente añade empresa o ciudad para reducir homónimos. El contexto se
   añade como frase exacta a todas las consultas y puede excluir resultados.
3. Pulsa **Generar dorks sin API**.
4. Abre cada consulta con **Buscar en Google** o **Buscar en Bing**.
   Se generan búsquedas por nombre, perfiles/publicaciones de LinkedIn y
   documentos PDF, DOC, DOCX y PPTX.
5. Revisa los resultados en el buscador y verifica identidad y fuentes.
6. Para filtraciones, pulsa **Comprobar manualmente en HIBP** e introduce
   tu correo autorizado directamente en esa web. La demo no recoge el correo
   ni consulta, importa o confirma incidentes. Revisa las categorías de datos
   afectadas, no registros filtrados.
7. Puedes exportar el plan JSON. Todas las consultas figuran como
   `manual_pending` y la comprobación de filtraciones como `not_checked`.
   Abrir un enlace no cambia esos estados: la demo no observa la página externa.

## Privacidad y límites

- El servidor genera enlaces sin hacer peticiones externas. El nombre/contexto
  se envían a Google o Bing únicamente cuando abres sus enlaces.
- No se guardan nombres, consultas ni planes en disco o almacenamiento del
  navegador. El plan permanece en memoria mientras la página está abierta.
  Una exportación manual y el historial del buscador pueden conservarlo.
- No hay scraping, acceso autenticado a LinkedIn ni elusión de CAPTCHA.
- No se descargan ni analizan documentos. No se buscan registros de leaks.
- Los buscadores pueden interpretar operadores de manera diferente o pedir
  CAPTCHA. Usa su interfaz normal; la cobertura nunca es exhaustiva.
- Coincidir por nombre no prueba identidad.
- Los dorks no confirman si tus datos se filtraron. HIBP muestra incidentes
  conocidos y categorías: no prueba que todos esos campos de tu registro se
  expusieran. Un resultado negativo no descarta filtraciones.
- Los enlaces de HIBP no incluyen el correo en la URL. El tratamiento de datos
  de Google, Bing y HIBP se rige por sus políticas.

## Validación

```bash
python3 -m unittest discover -s tests -v
node --check static/app.js
```

Las pruebas validan dorks, codificación de enlaces, ausencia de consultas
externas y rutas HTTP con un servidor local efímero. No buscan personas reales.
La comprobación JavaScript requiere Node.js; el servidor no lo necesita.
