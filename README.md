# OSINT · Autoauditoría de huella digital

Demo en Python con interfaz web en español, pensada para ejecutarse **siempre en
GitHub Codespaces**. Sin dependencias externas (solo biblioteca estándar) y sin
base de datos. Sirve para revisar **tu propia** huella pública o la de alguien
que te haya dado su consentimiento.

Tiene dos paneles independientes:

1. **Dorks sin API:** prepara búsquedas manuales para Google y Bing. No hace
   peticiones externas.
2. **Filtraciones con API:** consulta HIBP o XposedOrNot y lista las brechas
   conocidas, con enlaces de búsqueda sobre cada una.

## Ejecutar en Codespaces (terminal)

Requiere Python 3.10 o superior (ya incluido en el Codespace). Todo se hace en
la terminal del propio Codespace, desde la raíz del repositorio:

```bash
# 1. (Opcional) clave de pago de HIBP para buscar correos con HIBP
export HIBP_API_KEY=tu_clave

# 2. Arrancar el servidor en segundo plano (puerto 8000)
python3 server.py > /tmp/server.log 2>&1 &

# 3. Comprobar que responde (debe imprimir 200)
curl -s -o /dev/null -w "%{http_code}\n" -H "Host: ${CODESPACE_NAME}-8000.${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN}" localhost:8000/

# 4. Mostrar la URL para abrirla en el navegador
echo "https://${CODESPACE_NAME}-8000.${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN}"
```

- Para verlo en primer plano (y parar con Ctrl+C): `python3 server.py`.
- Para otro puerto: `python3 server.py --port 8001` y usa ese puerto en la URL.
- Si el puerto 8000 ya está en uso, detén el servidor anterior antes de arrancar.
- Abre la URL en el navegador e inicia sesión en GitHub si te lo pide. También
  puedes usar la pestaña **Puertos** de VS Code (clic derecho en el puerto >
  *Abrir en el navegador*) o ver la URL con `gh codespace ports`.
- Los errores del servidor se ven con `cat /tmp/server.log`.

- El servidor escucha solo en `127.0.0.1` y acepta únicamente `localhost`,
  `127.0.0.1` y la URL reenviada de **tu propio** Codespace. Cualquier otro
  host u origen recibe 403.
- Deja el puerto en visibilidad **Privada**. No lo hagas público: la app no
  tiene autenticación propia y depende del acceso privado de GitHub.

## Panel 1 · Dorks sin API

Genera 7 consultas en 3 categorías, cada una con enlace a Google y a Bing:

| Categoría | Consultas |
| --- | --- |
| Web | nombre (+ contexto) |
| LinkedIn | `site:linkedin.com/in/` y `site:linkedin.com/posts/` |
| Documentos | `filetype:` pdf, doc, docx, pptx |

1. Introduce tu nombre completo y confirma autoauditoría o consentimiento.
2. Opcional: añade empresa o ciudad para reducir homónimos. El contexto se
   añade como frase exacta a todas las consultas y puede excluir resultados.
3. Pulsa **Generar dorks sin API** y abre cada consulta con **Buscar en Google**
   o **Buscar en Bing**.
4. Revisa los resultados en el buscador y verifica identidad y fuentes.
5. Puedes exportar el plan JSON: las consultas figuran como `manual_pending` y
   las filtraciones como `not_checked`. Abrir un enlace no cambia esos
   estados: la demo no observa la página externa.

## Panel 2 · Filtraciones con API

Ruta `POST /api/breaches` ([hibp.py](hibp.py) y [xon.py](xon.py)). **Este panel
sí envía la consulta a HIBP o XposedOrNot**, según el tipo elegido.

| Tipo | Fuente | Coste | Clave |
| --- | --- | --- | --- |
| Correo | XposedOrNot | **Gratis** (≈25 consultas/hora y 100/día por IP) | No |
| Correo | HIBP | De pago | `HIBP_API_KEY` |
| Dominio | HIBP (catálogo público) | Gratis | No |
| Nombre de brecha | HIBP (catálogo público) | Gratis | No |

- **Teléfono y nombre de persona no están soportados** por ninguna de estas
  fuentes; la API los rechaza con un mensaje claro.
- **XposedOrNot** es la opción gratuita para correo: no necesita clave y, cuando
  existe, enlaza a la noticia de cada brecha.
- **HIBP con correo** exige una clave de pago (<https://haveibeenpwned.com/API/Key>).
  Antes de arrancar: `export HIBP_API_KEY=tu_clave`. La clave solo se lee en el
  servidor y nunca se devuelve, guarda ni registra.
- El resultado es una lista de brechas (fecha, número de registros, categorías
  de datos) y, por cada una, enlaces a su ficha y a búsquedas de Google y Bing
  sobre la brecha. No busca ni muestra datos filtrados.
- Si se supera un límite, la app muestra el aviso y puedes reintentar después.

## Estructura

| Archivo | Función |
| --- | --- |
| [osint_agent.py](osint_agent.py) | Validación de entrada y generación de dorks (sin red). |
| [hibp.py](hibp.py) | Validación y consulta de filtraciones; HIBP y resultado común. |
| [xon.py](xon.py) | Consulta gratuita de correo en XposedOrNot. |
| [server.py](server.py) | Servidor HTTP con cabeceras de seguridad y rutas `/api/investigate` y `/api/breaches`. |
| [static/](static) | Interfaz web (HTML, CSS y JS sin dependencias). |
| [tests/](tests) | Pruebas con red simulada. |
| [.github/skills/osint-self-audit/SKILL.md](.github/skills/osint-self-audit/SKILL.md) | Skill de Copilot con las guidelines del proyecto. |

## Skill de Copilot

[SKILL.md](.github/skills/osint-self-audit/SKILL.md) recoge las guidelines
generales (sin código) para que Copilot replique o amplíe esta demo: objetivo,
entorno solo Codespaces, stack, fuentes y costes, reglas de privacidad y
seguridad, calidad y cómo añadir un proveedor nuevo. Para reutilizarla, copia
esa carpeta a `.github/skills/osint-self-audit/` de otro repositorio. Si cambian
las fuentes, límites o convenciones, actualiza ese archivo junto con este README.

## Privacidad y límites

- Los dorks se generan sin peticiones externas. El nombre y contexto se envían a
  Google o Bing solo cuando abres sus enlaces.
- En el panel de filtraciones, el correo, dominio o nombre de brecha se envían a
  HIBP o XposedOrNot (según el tipo) y se rigen por sus políticas. No se
  registran en logs del servidor.
- No se guardan nombres, correos, consultas ni resultados en disco ni en el
  almacenamiento del navegador; permanecen en memoria mientras la página está
  abierta. Una exportación manual y el historial del buscador pueden conservarlos.
- No hay scraping, acceso autenticado a LinkedIn ni elusión de CAPTCHA.
- No se descargan ni analizan documentos ni se buscan registros filtrados.
- Los buscadores pueden interpretar operadores de manera diferente o pedir
  CAPTCHA; la cobertura nunca es exhaustiva.
- Coincidir por nombre no prueba identidad.
- Las fuentes de filtraciones listan incidentes conocidos y categorías de datos,
  no prueban que todos esos campos de tu registro se expusieran. Un resultado
  vacío no descarta filtraciones.

## Validación

```bash
python3 -m unittest discover -s tests -v
node --check static/app.js
```

Las pruebas cubren dorks, codificación de enlaces, validación, errores HTTP de
HIBP y XposedOrNot, ausencia de clave, hosts permitidos y rutas del servidor,
siempre con red simulada y sin buscar personas reales. `node --check` requiere
Node.js (incluido en Codespaces); el servidor no lo necesita.
