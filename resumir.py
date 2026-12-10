"""Una sola llamada a Gemini Flash-Lite: elige, agrupa y redacta. Publica el JSON para la web."""
import json, pathlib, os, re, sys
from datetime import datetime
from typing import Literal
from zoneinfo import ZoneInfo

from google import genai
from google.genai import errors, types
from pydantic import BaseModel

BASE = pathlib.Path(__file__).parent
DATOS = BASE / "web" / "data"
# Vacío = elige solo el Flash-Lite estable más reciente (la línea más barata de Gemini).
# Para fijar uno: variable de entorno MODELO=gemini-x.y-flash-lite
MODELO = os.getenv("MODELO", "")
ZONA = ZoneInfo(os.getenv("ZONA_HORARIA", "America/Bogota"))
CUPOS = {"mundo": 8, "latam": 12, "tecnologia": 7, "bolsa": 7}
DIAS_EN_INDICE = 90


class Noticia(BaseModel):
    categoria: Literal["mundo", "latam", "tecnologia", "bolsa"]
    ids: list[str]          # ids de los titulares de origen (una misma historia puede tener varios)
    titulo: str
    resumen: str
    etiquetas: list[str]


class Resumen(BaseModel):
    panorama: str
    noticias: list[Noticia]


SISTEMA = """Eres el editor de un resumen diario de noticias. Recibes titulares ya descargados con un id entre corchetes.

Tarea:
1. Elige las noticias más importantes de cada sección, como máximo: {cupos}. Si una sección tiene poco material relevante, pon menos.
2. Junta titulares solo si cuentan exactamente el mismo hecho; temas distintos del mismo país o empresa van en noticias separadas (o elige el más importante). Cada noticia trata un solo hecho.
3. Para cada noticia escribe en español neutro:
   - titulo: claro y corto (máx. 12 palabras), sin clickbait.
   - resumen: 2 frases (máx. 45 palabras): qué pasó y por qué importa. Usa solo la información de los titulares y extractos; no inventes cifras ni datos.
   - etiquetas: 1 a 3 palabras clave (países, empresas, temas), para el buscador.
4. panorama: 2 o 3 frases con lo más importante del día en todas las secciones.
5. Ordena las noticias de cada sección de más a menos importante.

Usa solo ids que aparecen en la lista. No incluyas farándula, moda, celebridades ni curiosidades.

Intereses del lector:
{intereses}"""


def elegir_flash_lite(client):
    """Busca en la API el Flash-Lite de texto más reciente; evita depender de un nombre fijo."""
    candidatos = []
    for m in client.models.list():
        nombre = m.name.removeprefix("models/")
        if "flash-lite" not in nombre or "generateContent" not in (m.supported_actions or []):
            continue
        if re.search(r"tts|image|audio|live|embed", nombre):
            continue
        v = re.match(r"gemini-(\d+(?:\.\d+)?)", nombre)
        if v:
            inestable = bool(re.search(r"preview|exp|latest", nombre))
            candidatos.append((not inestable, float(v.group(1)), -len(nombre), nombre))
    if not candidatos:
        sys.exit("No encontré ningún modelo Flash-Lite disponible para esta clave.")
    elegido = max(candidatos)[3]
    print("Flash-Lite disponibles:", ", ".join(sorted(c[3] for c in candidatos)))
    return elegido


def main():
    titulares = json.loads((BASE / "salida" / "titulares.json").read_text(encoding="utf-8"))
    if not titulares:
        print("Nada nuevo: no se llama al modelo (0 tokens).")
        return
    por_id = {t["id"]: t for t in titulares}
    intereses = (BASE / "intereses.md").read_text(encoding="utf-8")
    texto = "\n".join(
        f"[{t['id']}] ({t['categoria']}) {t['titulo']}" + (f" | {t['extracto']}" if t["extracto"] else "")
        for t in titulares)
    cupos = ", ".join(f"{k} {v}" for k, v in CUPOS.items())

    client = genai.Client()   # lee la clave de la variable de entorno GEMINI_API_KEY
    config = types.GenerateContentConfig(
        system_instruction=SISTEMA.format(cupos=cupos, intereses=intereses),
        response_mime_type="application/json",
        response_schema=Resumen,
        max_output_tokens=16000,
    )
    modelo = MODELO or elegir_flash_lite(client)
    try:
        r = client.models.generate_content(model=modelo, contents="Titulares de hoy:\n" + texto, config=config)
    except errors.ClientError as e:
        if e.code != 404 or not MODELO:
            raise
        print(f"El modelo {modelo} no existe; busco otro Flash-Lite.")
        modelo = elegir_flash_lite(client)
        r = client.models.generate_content(model=modelo, contents="Titulares de hoy:\n" + texto, config=config)
    print("Modelo usado:", modelo)
    res = r.parsed
    if not isinstance(res, Resumen):
        fin = r.candidates[0].finish_reason if r.candidates else "sin respuesta"
        sys.exit(f"Respuesta incompleta del modelo ({fin}); no se publica.")
    uso = r.usage_metadata
    tokens_in, tokens_out = uso.prompt_token_count or 0, uso.candidates_token_count or 0

    noticias = []
    for n in res.noticias:
        origen = [por_id[i] for i in dict.fromkeys(n.ids) if i in por_id]
        if not origen:                       # descarta ids inventados
            continue
        noticias.append({
            "categoria": n.categoria,
            "titulo": n.titulo,
            "resumen": n.resumen,
            "etiquetas": n.etiquetas,
            "fuentes": [{"nombre": o["fuente"], "enlace": o["enlace"]} for o in origen],
        })

    ahora = datetime.now(ZONA)
    hoy = ahora.date().isoformat()
    salida = {
        "fecha": hoy,
        "generado": ahora.isoformat(timespec="minutes"),
        "panorama": res.panorama,
        "noticias": noticias,
        "uso": {"modelo": modelo, "entrada": tokens_in, "salida": tokens_out},
    }
    DATOS.mkdir(parents=True, exist_ok=True)
    previo_f = DATOS / f"{hoy}.json"
    if previo_f.exists():                    # segunda corrida del día: suma, no reemplaza
        previo = json.loads(previo_f.read_text(encoding="utf-8"))
        salida["noticias"] += previo.get("noticias", [])
    (DATOS / f"{hoy}.json").write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")

    # índice de días disponibles (lo usa la web para navegar y buscar)
    idx_f = DATOS / "index.json"
    idx = json.loads(idx_f.read_text(encoding="utf-8")) if idx_f.exists() else {"dias": []}
    dias = sorted({*idx["dias"], hoy}, reverse=True)[:DIAS_EN_INDICE]
    idx_f.write_text(json.dumps({"dias": dias, "actualizado": salida["generado"]}, indent=1), encoding="utf-8")

    # solo ahora marcamos los titulares como vistos: si algo falla, mañana se reintentan
    vistos_f = BASE / "estado" / "vistos.json"
    vistos = json.loads(vistos_f.read_text()) if vistos_f.exists() else []
    vistos = list(dict.fromkeys(vistos + [t["hash"] for t in titulares]))[-5000:]
    vistos_f.parent.mkdir(exist_ok=True)
    vistos_f.write_text(json.dumps(vistos))

    print(f"{len(noticias)} noticias publicadas en web/data/{hoy}.json")
    print("tokens:", tokens_in, "entrada /", tokens_out, "salida")


if __name__ == "__main__":
    main()
