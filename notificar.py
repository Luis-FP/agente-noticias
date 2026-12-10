"""Envía por Telegram el aviso que dejó resumir.py o ultima_hora.py en salida/aviso.json (0 tokens).

Necesita TELEGRAM_TOKEN y TELEGRAM_CHAT_ID (secretos del repo). SITIO_URL es opcional: agrega el enlace a la web.
Si falta algo o Telegram falla, avisa en el log pero no rompe el workflow.
"""
import html, json, os, pathlib, sys, urllib.parse, urllib.request

BASE = pathlib.Path(__file__).parent
AVISO = BASE / "salida" / "aviso.json"


def guardar_aviso(tipo, noticias, panorama=None):
    """Lo llaman resumir.py y ultima_hora.py: deja listo el aviso para este script."""
    AVISO.parent.mkdir(exist_ok=True)
    AVISO.write_text(json.dumps({"tipo": tipo, "panorama": panorama, "noticias": noticias},
                                ensure_ascii=False), encoding="utf-8")


def armar_mensaje(aviso, sitio):
    e = html.escape
    if aviso["tipo"] == "ultima_hora":
        partes = []
        for n in aviso["noticias"]:
            f = n["fuentes"][0]
            partes.append(f"🔴 <b>Última hora · {e(n['titulo'])}</b>\n{e(n['resumen'])}\n"
                          f"<a href=\"{e(f['enlace'], quote=True)}\">{e(f['nombre'] or 'Fuente')}</a>")
        texto = "\n\n".join(partes)
    else:
        conteo = {}
        for n in aviso["noticias"]:
            conteo[n["categoria"]] = conteo.get(n["categoria"], 0) + 1
        nombres = {"mundo": "Mundo", "latam": "Latinoamérica", "tecnologia": "Tecnología", "bolsa": "Bolsa EE.UU."}
        resumen = " · ".join(f"{nombres.get(k, k)} {v}" for k, v in conteo.items())
        texto = f"📰 <b>Resumen del día</b>\n{e(aviso['panorama'] or '')}\n\n{e(resumen)}"
    if sitio:
        texto += f"\n\n<a href=\"{e(sitio, quote=True)}\">Abrir el resumen completo</a>"
    return texto


def main():
    token, chat = os.getenv("TELEGRAM_TOKEN"), os.getenv("TELEGRAM_CHAT_ID")
    if not AVISO.exists():
        print("No hay nada que avisar.")
        return
    if not token or not chat:
        print("::warning::Faltan TELEGRAM_TOKEN o TELEGRAM_CHAT_ID: no se envía el aviso.")
        return
    aviso = json.loads(AVISO.read_text(encoding="utf-8"))
    datos = urllib.parse.urlencode({
        "chat_id": chat,
        "text": armar_mensaje(aviso, os.getenv("SITIO_URL", "").strip())[:4000],
        "parse_mode": "HTML",
        "disable_web_page_preview": "true",
    }).encode()
    try:
        with urllib.request.urlopen(f"https://api.telegram.org/bot{token}/sendMessage", datos, timeout=20) as r:
            print("Aviso enviado por Telegram:", json.load(r).get("ok"))
    except Exception as ex:   # sin detalles de la URL: contiene el token
        print(f"::warning::No se pudo enviar el aviso por Telegram ({type(ex).__name__} {getattr(ex, 'code', '')}).")


if __name__ == "__main__":
    sys.exit(main())
