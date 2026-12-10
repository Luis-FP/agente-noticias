"""Una sola llamada a Gemini Flash-Lite: elige, agrupa y redacta. Publica el JSON para la web."""
import json, pathlib, os, re, sys
from datetime import datetime
from typing import Literal
from zoneinfo import ZoneInfo

from google import genai
from google.genai import errors, types
from pydantic import BaseModel

from notificar import AVISO, guardar_aviso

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


def cargar_titulares():
    return json.loads((BASE / "salida" / "titulares.json").read_text(encoding="utf-8"))


def como_texto(titulares):
    return "\n".join(
        f"[{t['id']}] ({t['categoria']}) {t['titulo']}" + (f" | {t['extracto']}" if t["extracto"] else "")
        for t in titulares)


def llamar(sistema, contenido, esquema):
    """La única llamada al modelo. Devuelve (respuesta validada, modelo, tokens_in, tokens_out)."""
    client = genai.Client()   # lee la clave de la variable de entorno GEMINI_API_KEY
    config = types.GenerateContentConfig(
        system_instruction=sistema,
        response_mime_type="application/json",
        response_schema=esquema,
        max_output_tokens=16000,
    )
    modelo = MODELO or elegir_flash_lite(client)
    try:
        r = client.models.generate_content(model=modelo, contents=contenido, config=config)
    except errors.ClientError as e:
        if e.code != 404 or not MODELO:
            raise
        print(f"El modelo {modelo} no existe; busco otro Flash-Lite.")
        modelo = elegir_flash_lite(client)
        r = client.models.generate_content(model=modelo, contents=contenido, config=config)
    print("Modelo usado:", modelo)
    if not isinstance(r.parsed, esquema):
        fin = r.candidates[0].finish_reason if r.candidates else "sin respuesta"
        sys.exit(f"Respuesta incompleta del modelo ({fin}); no se publica.")
    uso = r.usage_metadata
    tokens_in, tokens_out = uso.prompt_token_count or 0, uso.candidates_token_count or 0
    print("tokens:", tokens_in, "entrada /", tokens_out, "salida")
    return r.parsed, modelo, tokens_in, tokens_out


def armar(noticias_modelo, por_id, extra=None):
    """Pasa de la respuesta del modelo a noticias con fuentes reales (descarta ids inventados)."""
    noticias = []
    for n in noticias_modelo:
        origen = [por_id[i] for i in dict.fromkeys(n.ids) if i in por_id]
        if not origen:
            continue
        noticias.append({
            "categoria": n.categoria,
            "titulo": n.titulo,
            "resumen": n.resumen,
            "etiquetas": n.etiquetas,
            "fuentes": [{"nombre": o["fuente"], "enlace": o["enlace"]} for o in origen],
            **(extra or {}),
        })
    return noticias


def publicadas_recientes(dias=2):
    """Títulos ya publicados en los últimos días (para que el modelo no los repita)."""
    titulos = []
    for f in sorted(DATOS.glob("????-??-??.json"))[-dias:]:
        titulos += [n["titulo"] for n in json.loads(f.read_text(encoding="utf-8")).get("noticias", [])]
    return titulos


def publicar(nuevas, uso, panorama=None):
    """Agrega noticias al archivo del día (sin borrar las que ya estaban) y actualiza el índice."""
    ahora = datetime.now(ZONA)
    hoy = ahora.date().isoformat()
    DATOS.mkdir(parents=True, exist_ok=True)
    dia_f = DATOS / f"{hoy}.json"
    previo = json.loads(dia_f.read_text(encoding="utf-8")) if dia_f.exists() else {}
    salida = {
        "fecha": hoy,
        "generado": ahora.isoformat(timespec="minutes"),
        "panorama": panorama if panorama is not None else previo.get("panorama", ""),
        "noticias": nuevas + previo.get("noticias", []),
        "uso": uso,
    }
    dia_f.write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")

    # índice de días disponibles (lo usa la web para navegar y buscar)
    idx_f = DATOS / "index.json"
    idx = json.loads(idx_f.read_text(encoding="utf-8")) if idx_f.exists() else {"dias": []}
    dias = sorted({*idx["dias"], hoy}, reverse=True)[:DIAS_EN_INDICE]
    idx_f.write_text(json.dumps({"dias": dias, "actualizado": salida["generado"]}, indent=1), encoding="utf-8")
    print(f"{len(nuevas)} noticias publicadas en web/data/{hoy}.json")


def marcar(archivo, hashes, tope=5000):
    f = BASE / "estado" / archivo
    lista = json.loads(f.read_text()) if f.exists() else []
    f.parent.mkdir(exist_ok=True)
    f.write_text(json.dumps(list(dict.fromkeys(lista + list(hashes)))[-tope:]))


def resumen_hecho_hoy():
    """True si hoy ya se publicó el resumen de la mañana (la última hora sola no cuenta)."""
    dia_f = DATOS / f"{datetime.now(ZONA).date().isoformat()}.json"
    return dia_f.exists() and bool(json.loads(dia_f.read_text(encoding="utf-8")).get("panorama"))


def main():
    AVISO.unlink(missing_ok=True)
    # el workflow tiene varios horarios de respaldo: solo el primero que llegue hace el resumen
    if resumen_hecho_hoy() and os.getenv("FORZAR", "").lower() != "true":
        print("El resumen de hoy ya está publicado: no se repite (0 tokens).")
        return
    titulares = cargar_titulares()
    if not titulares:
        print("Nada nuevo: no se llama al modelo (0 tokens).")
        return
    intereses = (BASE / "intereses.md").read_text(encoding="utf-8")
    cupos = ", ".join(f"{k} {v}" for k, v in CUPOS.items())
    contenido = "Titulares de hoy:\n" + como_texto(titulares)
    ya = publicadas_recientes()
    if ya:
        contenido += "\n\nYa publicadas en las últimas horas (no las repitas):\n" + "\n".join(f"- {t}" for t in ya)

    res, modelo, t_in, t_out = llamar(SISTEMA.format(cupos=cupos, intereses=intereses), contenido, Resumen)
    noticias = armar(res.noticias, {t["id"]: t for t in titulares})
    publicar(noticias, {"modelo": modelo, "entrada": t_in, "salida": t_out}, panorama=res.panorama)
    guardar_aviso("diario", noticias, res.panorama)

    # solo ahora marcamos los titulares como vistos: si algo falla, mañana se reintentan
    marcar("vistos.json", (t["hash"] for t in titulares))


if __name__ == "__main__":
    main()
