"""Última hora: revisa los titulares nuevos del día y publica solo los realmente importantes.

Corre varias veces al día (workflow ultima-hora.yml) después de `MODO=ultima_hora python recolectar.py`.
Lo normal es que no publique nada. No toca vistos.json salvo para lo que publica: el resumen
de la mañana siguiente sigue viendo todo lo demás.
"""
from datetime import datetime

from pydantic import BaseModel

from notificar import AVISO, guardar_aviso

from resumir import (BASE, ZONA, Noticia, armar, cargar_titulares, como_texto, llamar, marcar,
                     publicadas_recientes, publicar)

MAXIMO = 3


class UltimaHora(BaseModel):
    noticias: list[Noticia]


SISTEMA = """Eres el editor de "última hora" de un resumen de noticias. Recibes titulares nuevos con un id entre corchetes.

Publica SOLO lo que no puede esperar al resumen de mañana: hechos graves o con impacto inmediato, por ejemplo
decisiones de la Reserva Federal, caídas o subidas fuertes del mercado de EE.UU., ataques, golpes de Estado,
resultados electorales, catástrofes con víctimas, renuncias o arrestos de jefes de Estado, anuncios
tecnológicos de gran alcance. Noticias normales, análisis, opinión o seguimiento de temas conocidos: NO.

- Lo normal es que no haya ninguna: en ese caso devuelve una lista vacía.
- Máximo {maximo} noticias. Cada noticia trata un solo hecho; junta ids solo si cuentan exactamente lo mismo.
- No repitas nada de la lista "Ya publicadas".
- titulo: máx. 12 palabras, sin clickbait. resumen: 2 frases (máx. 45 palabras), solo con lo que dicen los titulares.
- etiquetas: 1 a 3 palabras clave. Español neutro. Usa solo ids de la lista.

Intereses del lector:
{intereses}"""


def main():
    AVISO.unlink(missing_ok=True)
    titulares = cargar_titulares()
    if not titulares:
        print("Nada nuevo: no se llama al modelo (0 tokens).")
        return
    intereses = (BASE / "intereses.md").read_text(encoding="utf-8")
    contenido = "Titulares nuevos:\n" + como_texto(titulares)
    ya = publicadas_recientes()
    if ya:
        contenido += "\n\nYa publicadas (no las repitas):\n" + "\n".join(f"- {t}" for t in ya)

    res, modelo, t_in, t_out = llamar(SISTEMA.format(maximo=MAXIMO, intereses=intereses), contenido, UltimaHora)
    hora = datetime.now(ZONA).strftime("%H:%M")
    nuevas = armar(res.noticias[:MAXIMO], {t["id"]: t for t in titulares}, extra={"ultima_hora": hora})

    if nuevas:
        publicar(nuevas, {"modelo": modelo, "entrada": t_in, "salida": t_out})
        guardar_aviso("ultima_hora", nuevas)
        # lo publicado ya no debe volver en el resumen de mañana
        publicados = {i for n in res.noticias[:MAXIMO] for i in n.ids}
        marcar("vistos.json", (t["hash"] for t in titulares if t["id"] in publicados))
    else:
        print("Nada urgente: no se publica.")
    # todo lo revisado no se vuelve a evaluar en la próxima corrida de última hora
    marcar("evaluados.json", (t["hash"] for t in titulares), tope=3000)


if __name__ == "__main__":
    main()
