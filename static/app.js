const form = document.querySelector("#audit-form");
const status = document.querySelector("#status");
const submit = document.querySelector("#submit");
let currentReport = null;

function element(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function sourceLink(title, url) {
  const link = element("a", title);
  const parsed = new URL(url);
  if (!["http:", "https:"].includes(parsed.protocol)) throw new Error("Fuente con URL no válida.");
  link.href = parsed.href;
  link.target = "_blank";
  link.rel = "noopener noreferrer";
  return link;
}

function render(report) {
  document.querySelector("#summary").textContent =
    `${report.subject} · ${report.queries.length} dorks generados · ${new Date(report.generated_at).toLocaleString("es")} · Fuentes aún no consultadas`;
  const limits = document.querySelector("#limitations");
  limits.replaceChildren(...report.limitations.map(text => element("li", text)));
  const queries = document.querySelector("#queries");
  queries.replaceChildren(...report.queries.map(query => {
    const card = element("article", undefined, "card");
    card.append(element("strong", query.category), element("p", query.query),
      element("p", "Búsqueda manual pendiente. Abrir el enlace no confirma resultados.", "muted"),
      sourceLink("Buscar en Google", query.links.google),
      element("span", " · "),
      sourceLink("Buscar en Bing", query.links.bing));
    return card;
  }));
  const breaches = document.querySelector("#breaches");
  breaches.replaceChildren(element("p", `No comprobado: ${report.breaches.message}`),
    sourceLink("Comprobar manualmente en HIBP", report.breaches.source));
  document.querySelector("#report").hidden = false;
}

form.addEventListener("submit", async event => {
  event.preventDefault();
  const data = new FormData(form);
  submit.disabled = true;
  currentReport = null;
  document.querySelector("#report").hidden = true;
  status.textContent = "Generando plan de búsqueda…";
  try {
    const response = await fetch("/api/investigate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        name: data.get("name"), context: data.get("context"), consent: data.has("consent"),
      }),
    });
    const report = await response.json();
    if (!response.ok) throw new Error(report.error || `Error HTTP ${response.status}`);
    render(report);
    currentReport = report;
    status.textContent = "Dorks preparados sin API. Abre las búsquedas y revisa las fuentes; las filtraciones siguen sin comprobar.";
  } catch (error) {
    document.querySelector("#report").hidden = true;
    status.textContent = `No se pudo generar el plan: ${error.message}`;
  } finally {
    submit.disabled = false;
  }
});

document.querySelector("#download").addEventListener("click", () => {
  if (!currentReport) return;
  const blob = new Blob([JSON.stringify(currentReport, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const link = element("a");
  link.href = url;
  link.download = "plan-dorks-osint.json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});

const hibpForm = document.querySelector("#hibp-form");
const hibpStatus = document.querySelector("#hibp-status");
const hibpResults = document.querySelector("#hibp-results");

function renderBreaches(result) {
  const items = result.breaches.map(breach => {
    const card = element("article", undefined, "card");
    const meta = [breach.breach_date, breach.domain,
      breach.pwn_count ? `${breach.pwn_count.toLocaleString("es")} cuentas` : ""].filter(Boolean).join(" · ");
    card.append(element("strong", breach.title), element("p", meta, "muted"),
      element("p", `Datos afectados: ${breach.data_classes.join(", ") || "no indicado"}`),
      ...(breach.info_url ? [sourceLink(breach.info_label, breach.info_url), element("span", " · ")] : []),
      sourceLink("Buscar en Google", breach.links.google), element("span", " · "),
      sourceLink("Buscar en Bing", breach.links.bing));
    return card;
  });
  const summary = element("p", `${result.total} brecha(s) encontradas en ${result.source}${result.truncated ? " (se muestran las 50 más recientes)" : ""}.`);
  hibpResults.replaceChildren(summary, ...items,
    ...result.limitations.map(text => element("p", text, "muted")));
}

hibpForm.addEventListener("submit", async event => {
  event.preventDefault();
  const data = new FormData(hibpForm);
  const button = document.querySelector("#hibp-submit");
  button.disabled = true;
  hibpResults.replaceChildren();
  hibpStatus.textContent = "Consultando…";
  try {
    const response = await fetch("/api/breaches", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ type: data.get("type"), value: data.get("value"), consent: data.has("consent") }),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || `Error HTTP ${response.status}`);
    renderBreaches(result);
    hibpStatus.textContent = "Consulta completada.";
  } catch (error) {
    hibpStatus.textContent = `No se pudo consultar: ${error.message}`;
  } finally {
    button.disabled = false;
  }
});
