"""Descarga los feeds RSS, filtra y deja los titulares listos para el modelo (0 tokens)."""
import feedparser, json, hashlib, pathlib, re, html, os
from datetime import datetime, timedelta, timezone

BASE = pathlib.Path(__file__).parent
# MODO=ultima_hora: solo lo de las últimas horas y que no se haya revisado en otra corrida de última hora
ULTIMA_HORA = os.getenv("MODO") == "ultima_hora"
HORAS = int(os.getenv("HORAS", 6 if ULTIMA_HORA else 26))   # ventana de noticias recientes
MAX_POR_FEED = 15                            # evita que un feed grande tape a los demás
MAX_POR_CATEGORIA = {"mundo": 30, "latam": 50, "tecnologia": 30, "bolsa": 30}  # titulares que verá el modelo
LARGO_EXTRACTO = 200
CATEGORIAS = ("mundo", "latam", "tecnologia", "bolsa")
EXCLUIR = [                                  # filtro barato por palabra (título en minúsculas)
    "horóscopo", "horoscopo", "farándula", "farandula", "famosos", "celebridad", "alfombra roja",
    "moda", "pasarela", "reality", "kardashian", "celebrity", "fashion", "red carpet", "horoscope",
    "met gala", "royal family", "gossip",
]
AGENTE = "Mozilla/5.0 (compatible; resumen-noticias/1.0)"


def leer_fuentes():
    fuentes, cat = [], None
    for linea in (BASE / "fuentes.txt").read_text(encoding="utf-8").splitlines():
        linea = linea.strip()
        if not linea or linea.startswith("#"):
            continue
        if m := re.fullmatch(r"\[(\w+)\]", linea):
            cat = m.group(1)
            assert cat in CATEGORIAS, f"Categoría desconocida: {cat}"
            continue
        url, _, nombre = (p.strip() for p in linea.partition("|"))
        fuentes.append((cat, url, nombre))
    return fuentes


def normalizar(titulo):
    return re.sub(r"\W+", " ", titulo.lower()).strip()


def limpiar(texto):
    texto = re.sub(r"<[^>]+>", " ", html.unescape(texto or ""))
    return re.sub(r"\s+", " ", texto).strip()


def main():
    vistos_f = BASE / "estado" / "vistos.json"
    vistos = set(json.loads(vistos_f.read_text())) if vistos_f.exists() else set()
    evaluados_f = BASE / "estado" / "evaluados.json"
    if ULTIMA_HORA and evaluados_f.exists():
        vistos |= set(json.loads(evaluados_f.read_text()))
    corte = datetime.now(timezone.utc) - timedelta(hours=HORAS)
    por_cat = {c: [] for c in CATEGORIAS}
    nuevos_hash = set()

    for n_feed, (cat, url, nombre) in enumerate(leer_fuentes()):
        feed = feedparser.parse(url, agent=AGENTE)
        if not feed.entries:
            print(f"  ! sin entradas: {url}")
            continue
        nombre_feed = nombre or limpiar(feed.feed.get("title", ""))
        n = 0
        for e in feed.entries:
            if n >= MAX_POR_FEED:
                break
            t = e.get("published_parsed") or e.get("updated_parsed")
            fecha = datetime(*t[:6], tzinfo=timezone.utc) if t else None
            if fecha and fecha < corte:
                continue
            titulo = limpiar(e.get("title", ""))
            fuente = nombre_feed
            # Google News: "Titular - Medio" → separa el medio
            if "news.google.com" in url:
                fuente = (e.get("source") or {}).get("title") or fuente
                if fuente and titulo.endswith(" - " + fuente):
                    titulo = titulo[: -len(fuente) - 3]
            if not titulo or any(p in titulo.lower() for p in EXCLUIR):
                continue
            h = hashlib.md5(normalizar(titulo).encode()).hexdigest()
            if h in vistos or h in nuevos_hash:   # ya visto otro día o repetido hoy
                continue
            nuevos_hash.add(h)
            extracto = limpiar(e.get("summary", ""))
            if normalizar(extracto).startswith(normalizar(titulo)[:40]):
                extracto = ""                      # Google News repite el título como resumen
            por_cat[cat].append({
                "categoria": cat,
                "titulo": titulo,
                "extracto": extracto[:LARGO_EXTRACTO],
                "fuente": fuente,
                "enlace": e.get("link", ""),
                "fecha": fecha.isoformat() if fecha else None,
                "hash": h,
                "_feed": n_feed,
            })
            n += 1

    items = []
    for cat in CATEGORIAS:
        # turnos entre feeds (lo más reciente de cada uno primero): todas las fuentes aportan
        feeds = {}
        for it in sorted(por_cat[cat], key=lambda x: x["fecha"] or "", reverse=True):
            feeds.setdefault(it.pop("_feed"), []).append(it)
        colas = list(feeds.values())
        lista = []
        while colas and len(lista) < MAX_POR_CATEGORIA[cat]:
            for c in list(colas):
                if len(lista) >= MAX_POR_CATEGORIA[cat]:
                    break
                lista.append(c.pop(0))
                if not c:
                    colas.remove(c)
        for i, it in enumerate(lista, 1):
            it["id"] = f"{cat[0]}{i}"          # m1, l1, t1, b1...
        items += lista
        print(f"  {cat:11s} {len(lista):3d} titulares")

    (BASE / "salida").mkdir(exist_ok=True)
    (BASE / "salida" / "titulares.json").write_text(
        json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
    print(len(items), "titulares nuevos")


if __name__ == "__main__":
    main()
