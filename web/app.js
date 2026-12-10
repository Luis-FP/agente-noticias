const SECCIONES = [
  { id: "todas", nombre: "Todas" },
  { id: "mundo", nombre: "Mundo" },
  { id: "latam", nombre: "Latinoamérica" },
  { id: "tecnologia", nombre: "Tecnología" },
  { id: "bolsa", nombre: "Bolsa EE.UU." },
];

const $ = (id) => document.getElementById(id);
const cache = new Map();
const estado = { dias: [], dia: null, seccion: "todas", q: "", todos: false,
  ocultarLeidas: localStorage.getItem("ocultarLeidas") === "1" };

// Noticias leídas: se guardan solo en este dispositivo (localStorage)
const leidas = new Set(JSON.parse(localStorage.getItem("leidas") || "[]"));
const clave = (n) => `${n._dia}|${n.titulo}`;
function marcarLeida(k, si) {
  si ? leidas.add(k) : leidas.delete(k);
  localStorage.setItem("leidas", JSON.stringify([...leidas].slice(-3000)));
}

const sinAcentos = (s) => s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
const escapar = (s) => String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const fechaLarga = (iso) =>
  new Date(iso + "T12:00:00").toLocaleDateString("es", { weekday: "long", day: "numeric", month: "long", year: "numeric" });
const fechaCorta = (iso) => new Date(iso + "T12:00:00").toLocaleDateString("es", { day: "numeric", month: "short" });
const fechaSelector = (iso, i) =>
  i === 0 ? "Hoy" : new Date(iso + "T12:00:00").toLocaleDateString("es", { weekday: "short", day: "numeric", month: "short" });

// Lleva al inicio de la lista sin esconderla bajo la barra fija (solo si ya se bajó)
function alInicio() {
  const main = document.querySelector("main");
  if (main.getBoundingClientRect().top < 0) main.scrollIntoView({ behavior: "smooth", block: "start" });
}

async function cargarDia(dia) {
  if (!cache.has(dia)) {
    cache.set(dia, fetch(`data/${dia}.json`, { cache: "no-cache" }).then((r) => (r.ok ? r.json() : null)).catch(() => null));
  }
  return cache.get(dia);
}

function terminos() {
  return sinAcentos(estado.q).split(/\s+/).filter(Boolean);
}

function coincide(n, ts) {
  if (!ts.length) return true;
  const texto = sinAcentos([n.titulo, n.resumen, ...(n.etiquetas || []), ...n.fuentes.map((f) => f.nombre)].join(" "));
  return ts.every((t) => texto.includes(t));
}

// Resalta los términos buscados sin romper el HTML (trabaja sobre texto ya escapado)
function resaltar(texto, ts) {
  let html = escapar(texto);
  if (!ts.length) return html;
  const plano = sinAcentos(html);
  const marcas = [];
  for (const t of ts) {
    const tt = sinAcentos(escapar(t));
    let i = plano.indexOf(tt);
    while (i !== -1) { marcas.push([i, i + tt.length]); i = plano.indexOf(tt, i + tt.length); }
  }
  if (!marcas.length) return html;
  marcas.sort((a, b) => a[0] - b[0]);
  let out = "", pos = 0;
  for (const [a, b] of marcas) {
    if (a < pos) continue;
    out += html.slice(pos, a) + "<mark>" + html.slice(a, b) + "</mark>";
    pos = b;
  }
  return out + html.slice(pos);
}

function tarjeta(n, ts, mostrarDia) {
  const unicas = [...new Map(n.fuentes.map((f) => [f.nombre || f.enlace, f])).values()]; // un enlace por medio
  const principal = unicas[0];
  const k = escapar(clave(n));
  const leida = leidas.has(clave(n));
  const enlace = (f, texto) => `<a href="${escapar(f.enlace)}" target="_blank" rel="noopener" data-k="${k}">${texto}</a>`;
  const fuentes = `<div class="meta fuentes"><span>${unicas.length > 1 ? "Fuentes:" : "Fuente:"}</span>${
    unicas.map((f) => enlace(f, escapar(f.nombre || "Fuente"))).join("")}</div>`;
  const etiquetas = (n.etiquetas || []).map((e) => `<span class="etiqueta">${resaltar(e, ts)}</span>`).join("");
  const urgente = n.ultima_hora ? `<span class="urgente">Última hora · ${escapar(n.ultima_hora)}</span>` : "";
  const dia = mostrarDia ? `<span class="dia">${fechaCorta(n._dia)}</span>` : "";
  return `<article class="${leida ? "leida" : ""}" data-k="${k}">
    ${urgente}<h3>${enlace(principal, resaltar(n.titulo, ts))}</h3>
    <p>${resaltar(n.resumen, ts)}</p>
    <div class="acciones">
      ${enlace(principal, `Ver noticia <span aria-hidden="true">↗</span>`).replace("<a ", '<a class="ver" ')}
      <button class="marcar" data-k="${k}" aria-pressed="${leida}">${leida ? "✓ Leída" : "Marcar como leída"}</button>
    </div>
    ${fuentes}
    ${dia || etiquetas ? `<div class="meta etiquetas">${dia}${etiquetas}</div>` : ""}
  </article>`;
}

// Cambia el estado de una tarjeta sin redibujar toda la lista (no mueve la pantalla)
function aplicarLeida(k, si) {
  marcarLeida(k, si);
  document.querySelectorAll("article[data-k]").forEach((a) => {
    if (a.dataset.k !== k) return;
    a.classList.toggle("leida", si);
    const b = a.querySelector(".marcar");
    b.setAttribute("aria-pressed", si);
    b.textContent = si ? "✓ Leída" : "Marcar como leída";
    if (si && estado.ocultarLeidas) setTimeout(() => render(), 600);
  });
}

async function render() {
  const ts = terminos();
  const global = estado.todos && ts.length > 0;
  const dias = global ? estado.dias : [estado.dia];
  $("estado").textContent = global ? "Buscando en todos los días…" : "";

  const datos = (await Promise.all(dias.map(cargarDia))).filter(Boolean);
  const todas = datos.flatMap((d) => d.noticias.map((n) => ({ ...n, _dia: d.fecha })));
  const filtradas = todas.filter((n) => coincide(n, ts) && !(estado.ocultarLeidas && leidas.has(clave(n))));

  // Chips con conteo
  $("chips").innerHTML = SECCIONES.map((s) => {
    const n = s.id === "todas" ? filtradas.length : filtradas.filter((x) => x.categoria === s.id).length;
    return `<button role="tab" data-s="${s.id}" aria-selected="${s.id === estado.seccion}">${s.nombre}<span class="n">${n}</span></button>`;
  }).join("") +
    `<button class="interruptor" data-t="ocultar" aria-pressed="${estado.ocultarLeidas}">${estado.ocultarLeidas ? "Mostrar leídas" : "Ocultar leídas"}</button>`;

  const actual = datos.find((d) => d.fecha === estado.dia);
  $("panorama").textContent = !global && !ts.length && estado.seccion === "todas" && actual ? actual.panorama : "";

  // En la vista general del día, la última hora va arriba en su propio bloque (la más reciente primero)
  const bloqueUrgente = estado.seccion === "todas" && !global;
  const urgentes = bloqueUrgente
    ? filtradas.filter((n) => n.ultima_hora).sort((a, b) => b.ultima_hora.localeCompare(a.ultima_hora))
    : [];
  const visibles = SECCIONES.slice(1).filter((s) => estado.seccion === "todas" || estado.seccion === s.id);
  const html = (urgentes.length
    ? `<section class="bloque-urgente"><h2>Última hora</h2>${urgentes.map((n) => tarjeta(n, ts, false)).join("")}</section>`
    : "") + visibles.map((s) => {
    const items = filtradas
      .filter((n) => n.categoria === s.id && !(bloqueUrgente && n.ultima_hora))
      .sort((a, b) => (b.ultima_hora ? 1 : 0) - (a.ultima_hora ? 1 : 0));
    if (!items.length) return "";
    return `<section style="--c: var(--${s.id})"><h2>${s.nombre}</h2>${items.map((n) => tarjeta(n, ts, global)).join("")}</section>`;
  }).join("");

  $("lista").innerHTML = html;
  if (!datos.length) $("estado").textContent = "Aún no hay resúmenes publicados.";
  else if (!html) $("estado").textContent = ts.length ? `Sin resultados para “${estado.q}”.`
    : estado.ocultarLeidas ? "Ya leíste todo lo de aquí. ✓" : "No hay noticias en esta sección.";
  else $("estado").textContent = global ? `${filtradas.length} resultados en ${datos.length} días` : "";

  const i = estado.dias.indexOf(estado.dia);
  $("anterior").disabled = i >= estado.dias.length - 1;
  $("siguiente").disabled = i <= 0;
  $("caja-todos").hidden = !ts.length;
  $("fecha-larga").textContent = global ? "Resultados de todos los días" : estado.dia ? fechaLarga(estado.dia) : "";
  if (actual) $("actualizado").textContent = `Actualizado: ${new Date(actual.generado).toLocaleString("es", { dateStyle: "medium", timeStyle: "short" })}`;
}

function irA(dia) {
  estado.dia = dia;
  $("selector-dia").value = dia;
  history.replaceState(null, "", dia === estado.dias[0] ? location.pathname : `#${dia}`);
  render();
  alInicio();
}

async function iniciar() {
  try {
    const idx = await fetch("data/index.json", { cache: "no-cache" }).then((r) => r.json());
    estado.dias = idx.dias || [];
  } catch { estado.dias = []; }

  $("selector-dia").innerHTML = estado.dias.map((d, i) => `<option value="${d}">${fechaSelector(d, i)}</option>`).join("");
  const pedido = location.hash.slice(1);
  estado.dia = estado.dias.includes(pedido) ? pedido : estado.dias[0];
  if (estado.dia) $("selector-dia").value = estado.dia;

  $("selector-dia").addEventListener("change", (e) => irA(e.target.value));
  $("anterior").addEventListener("click", () => irA(estado.dias[estado.dias.indexOf(estado.dia) + 1]));
  $("siguiente").addEventListener("click", () => irA(estado.dias[estado.dias.indexOf(estado.dia) - 1]));
  $("chips").addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    if (b.dataset.t === "ocultar") {
      estado.ocultarLeidas = !estado.ocultarLeidas;
      localStorage.setItem("ocultarLeidas", estado.ocultarLeidas ? "1" : "0");
      render();
      return;
    }
    estado.seccion = b.dataset.s; render(); alInicio();
  });
  let t;
  $("busqueda").addEventListener("input", (e) => {
    clearTimeout(t);
    t = setTimeout(() => { estado.q = e.target.value.trim(); render(); }, 150);
  });
  $("todos-dias").addEventListener("change", (e) => { estado.todos = e.target.checked; render(); });
  $("busqueda").addEventListener("keydown", (e) => { if (e.key === "Enter") e.target.blur(); }); // cierra el teclado
  // Marcar como leída: con el botón, o automáticamente al abrir la noticia
  $("lista").addEventListener("click", (e) => {
    const b = e.target.closest(".marcar");
    if (b) return aplicarLeida(b.dataset.k, b.getAttribute("aria-pressed") !== "true");
    const a = e.target.closest("a[data-k]");
    if (a) aplicarLeida(a.dataset.k, true);
  });
  $("arriba").addEventListener("click", () => window.scrollTo({ top: 0, behavior: "smooth" }));
  addEventListener("scroll", () => { $("arriba").hidden = scrollY < 800; }, { passive: true });
  document.addEventListener("keydown", (e) => {
    if (e.key === "/" && document.activeElement !== $("busqueda")) { e.preventDefault(); $("busqueda").focus(); }
  });

  render();
}

iniciar();
