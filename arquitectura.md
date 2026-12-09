Agente Autónomo - Feed noticias
Reglas:
• Determinista → código. Descargar feeds, quitar duplicados, filtrar por fecha o palabra clave, guardar archivos, enviar correos.
• Criterio → modelo : Elegir lo relevante para ti, agrupar por tema, redactar el resumen.
• Modelo más barato que funcione. El mas barato para resumir y clasificar; Otros modelos solo si la tarea lo exige.
• Una llamada, no una conversación. Un agente que se ejecuta una vez con todo lo necesario gasta mucho menos que uno que va y vuelve con herramientas.
Preparación en VS Code

1.  Extensión Claude Code de VS Code con sesión iniciada. Check.
2.  Comprueba que la terminal integrada reconoce claude --version. El modo sin interfaz (claude -p) es el que hará correr al agente solo.
3.  Comprueba que tenemos instalado Python 3 para los scripts deterministas: pip install feedparser.
4.  Crea una carpeta para el agente con esta estructura:
    agente-noticias/
    ├── CLAUDE.md # contexto fijo del proyecto (corto)
    ├── fuentes.txt # una URL de feed RSS por línea
    ├── intereses.md # qué te importa y qué no
    ├── recolectar.py # descarga y filtra (0 tokens)
    ├── run.sh # orquesta todo
    ├── .claude/
    │ ├── settings.json # permisos y hooks
    │ └── agents/
    │ └── resumidor.md # subagente con modelo barato
    └── salida/ # resúmenes diarios
    Tip: usa Claude Code dentro de VS Code para construir el agente (escribir y depurar los scripts). El agente en sí debe correr sin interfaz, con el mínimo de contexto.
    Las piezas de Claude Code para agentes
    Con cuatro piezas cubres casi cualquier agente: claude -p para correrlo solo, un subagente con modelo barato, un CLAUDE.md corto y permisos cerrados.
    Pieza
    Para qué sirve
    Impacto en tokens
    claude -p "tarea" (modo headless)
    Ejecuta una tarea sin interfaz y termina. Base de cualquier automatización.
    Alto ahorro: una sola pasada, sin charla
    --model haiku
    Elige el modelo por ejecución.
    El mayor ahorro de costo por token
    --max-turns N
    Limita cuántas vueltas puede dar el agente.
    Evita bucles que queman tokens
    --allowedTools / --disallowedTools
    Restringe herramientas (por ejemplo, sin WebFetch).
    Menos definiciones de herramientas y menos llamadas
    --output-format json
    Devuelve resultado y métricas (incluido el costo) para que tu script lo procese.
    Te deja medir cada ejecución
    CLAUDE.md
    Contexto que se carga siempre en el proyecto.
    Se paga en cada ejecución: mantenlo en pocas líneas
    Subagentes (.claude/agents/_.md)
    Agente especializado con su propio prompt, herramientas y modelo; trabaja en un contexto aparte.
    Ahorra: su lectura pesada no llena tu contexto principal
    Skills (.claude/skills/<nombre>/SKILL.md)
    Instrucciones que solo se cargan cuando hacen falta.
    Mejor que meter todo en CLAUDE.md
    Comandos slash (.claude/commands/_.md)
    Prompts reutilizables, por ejemplo /noticias.
    Prompts consistentes y cortos
    Hooks (settings.json)
    Ejecutan scripts antes o después de eventos (por ejemplo, validar o notificar).
    Corren fuera del modelo: 0 tokens
    MCP
    Conecta servicios externos (correo, Slack, bases de datos).
    Cada servidor añade definiciones; activa solo los que uses
    Ejemplo de subagente barato en .claude/agents/resumidor.md:

---

name: resumidor
description: Resume una lista de titulares según los intereses del usuario.
model: haiku
tools: Read, Write

---

Recibes un archivo con titulares y extractos. Lee intereses.md.
Selecciona máximo 10 noticias relevantes, agrúpalas por tema y
escribe para cada una: título, 2 líneas de por qué importa y el enlace.
No busques en la web. No leas artículos completos.
Comandos útiles mientras trabajas en VS Code: /cost (cuánto llevas), /clear (empieza limpio entre tareas) y /compact (resume la conversación cuando se alarga).
Ejemplo completo: tu resumen diario de noticias
El agente hace una sola llamada a Haiku con unos 60 titulares ya filtrados; todo lo demás es Python. Así un resumen diario cuesta una fracción de lo que costaría dejar que el modelo navegue los sitios.
El flujo:

1.  Recolectar (Python, 0 tokens): descarga los feeds RSS de tus fuentes.
2.  Filtrar (Python, 0 tokens): descarta lo de más de 24 horas, lo ya visto y lo que contiene palabras que no te interesan. Recorta cada extracto a 200 caracteres.
3.  Resumir (Haiku, 1 llamada): recibe titulares + tus intereses y devuelve el top 10 agrupado por tema.
4.  Entregar (shell, 0 tokens): guarda el Markdown y, si quieres, te lo envía.
    intereses.md
    Cuanto más concreto, mejor elige el modelo y menos texto devuelve.
    Me interesan: inteligencia artificial, economía de América Latina,
    logística y comercio, tecnología para pequeñas empresas.
    No me interesan: farándula, deportes, horóscopos.
    Formato: máximo 10 noticias, agrupadas por tema, 2 líneas cada una + enlace.
    Idioma: español.
    fuentes.txt
    Una URL de feed por línea (la mayoría de diarios y blogs publican RSS; busca "/rss" o "/feed" en el sitio).
    https://ejemplo-diario.com/rss
    https://ejemplo-tecnologia.com/feed

# las líneas con # se ignoran

recolectar.py
import feedparser, json, hashlib, pathlib, re, html
from datetime import datetime, timedelta, timezone

HORAS = 24 # solo noticias recientes
MAX_ITEMS = 60 # tope de titulares que verá el modelo
EXCLUIR = ["horóscopo", "farándula"] # filtro barato por palabra

fuentes = [l.strip() for l in open("fuentes.txt", encoding="utf-8")
if l.strip() and not l.startswith("#")]
vistos_f = pathlib.Path("vistos.json")
vistos = set(json.loads(vistos_f.read_text())) if vistos_f.exists() else set()
corte = datetime.now(timezone.utc) - timedelta(hours=HORAS)

items = []
for url in fuentes:
for e in feedparser.parse(url).entries:
t = e.get("published_parsed") or e.get("updated_parsed")
if t and datetime(\*t[:6], tzinfo=timezone.utc) < corte:
continue
titulo = e.get("title", "").strip()
if not titulo or any(p in titulo.lower() for p in EXCLUIR):
continue
h = hashlib.md5(titulo.lower().encode()).hexdigest()
if h in vistos: # evita repetir noticias de días anteriores
continue
vistos.add(h)
extracto = re.sub("<[^>]+>", "", html.unescape(e.get("summary", "")))[:200]
items.append(f"- {titulo} | {extracto} | {e.get('link', '')}")

pathlib.Path("salida").mkdir(exist_ok=True)
pathlib.Path("salida/titulares.txt").write_text("\n".join(items[:MAX_ITEMS]), encoding="utf-8")
vistos_f.write_text(json.dumps(list(vistos)[-5000:]))
print(len(items), "titulares nuevos")
run.sh (opción A: Claude Code sin interfaz)
Le pasamos el texto por la entrada estándar, así el modelo no gasta vueltas usando herramientas para leer archivos: responde en una sola pasada.
#!/bin/bash
set -e
cd "$(dirname "$0")"
python3 recolectar.py
[ -s salida/titulares.txt ] || exit 0   # nada nuevo = 0 tokens
FECHA=$(date +%F)

cat intereses.md salida/titulares.txt | claude -p \
 "Arriba están mis intereses y abajo los titulares de hoy. Elige las 10 noticias más importantes para mí, agrúpalas por tema y escribe 2 líneas por noticia con su enlace. Responde solo con el Markdown del resumen." \
 --model haiku --max-turns 1 --disallowedTools "WebFetch,WebSearch,Bash" \

> "salida/resumen-$FECHA.md"
> Para ver cuánto costó cada ejecución, cambia la salida a --output-format json y guarda el resultado en un log: incluye el costo y la duración.
> Opción B: llamar a la API directamente (lo más barato)
> Claude Code carga su propio prompt de sistema y sus herramientas en cada ejecución. Para un flujo fijo como este, una llamada directa a la API con el SDK de Python evita ese contexto extra. La API se factura por separado de tu suscripción y necesita una API key de la Claude Console.

# resumir.py (pip install anthropic; exporta ANTHROPIC_API_KEY)

import anthropic, pathlib, datetime
intereses = pathlib.Path("intereses.md").read_text(encoding="utf-8")
titulares = pathlib.Path("salida/titulares.txt").read_text(encoding="utf-8")
r = anthropic.Anthropic().messages.create(
model="claude-haiku-5-5",
max_tokens=1500, # tope de salida
system="Eres mi editor de noticias. " + intereses,
messages=[{"role": "user", "content": titulares}],
)
hoy = datetime.date.today().isoformat()
pathlib.Path(f"salida/resumen-{hoy}.md").write_text(r.content[0].text, encoding="utf-8")
print("tokens:", r.usage.input_tokens, "entrada /", r.usage.output_tokens, "salida")
Recomendación: construye y prueba con la opción A dentro de VS Code; si lo vas a correr a diario por meses, pasa a la opción B.
Programarlo para que corra solo
Un agente es autónomo cuando nadie tiene que lanzarlo: prográmalo en tu sistema operativo o en la nube.
Dónde
Cómo
Requisito
macOS / Linux
crontab -e y añade 30 6 \* \* \* /ruta/agente-noticias/run.sh (todos los días a las 6:30)
El equipo encendido a esa hora
Windows
Programador de tareas → Crear tarea básica → diaria → acción: python recolectar.py y luego python resumir.py (o run.sh vía Git Bash/WSL)
El equipo encendido a esa hora
GitHub Actions
Un workflow con schedule: cron que corre los dos scripts de Python y guarda la API key como secreto
Funciona aunque tu equipo esté apagado
Para recibirlo sin abrir nada, añade al final de run.sh el envío por correo, Telegram o Slack con un script normal (0 tokens). En cron, usa rutas absolutas y verifica que claude y python3 estén en el PATH del cron.

Para practicar: pide a Claude Code en VS Code "crea los archivos de la carpeta agente-noticias según esta guía", corre run.sh a mano, revisa el resumen y el costo, y solo entonces prográmalo.
