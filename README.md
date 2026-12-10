# Resumen diario de noticias

Mundo, Latinoamérica, tecnología y bolsa de EE.UU., sin farándula ni moda.
Python descarga y filtra los feeds RSS (0 tokens); Gemini Flash-Lite hace **una sola llamada** para elegir, agrupar y redactar. Una web estática en Vercel lo muestra con filtro por sección y buscador.

```
fuentes.txt ─► recolectar.py ─► salida/titulares.json ─► resumir.py (Gemini) ─► web/data/AAAA-MM-DD.json ─► web (Vercel)
                (RSS, filtros)                              (1 llamada)          + web/data/index.json
```

## Probar en local

```bash
pip install -r requirements.txt
export GEMINI_API_KEY=...                # clave de Google AI Studio: https://aistudio.google.com/apikey
bash run.sh                               # recolecta + resume
python -m http.server -d web 8000         # abre http://localhost:8000
```

## Ponerlo en marcha (una vez)

1. **GitHub**: crea un repositorio y sube esta carpeta.
2. **Secreto**: en el repo → Settings → Secrets and variables → Actions → New repository secret → nombre `GEMINI_API_KEY`.
3. **Vercel**: New Project → importa el repo. No hace falta configurar nada: `vercel.json` ya indica que se sirve la carpeta `web/` sin build.
4. **Primera corrida**: en GitHub → Actions → "Resumen diario de noticias" → Run workflow.

Desde ahí corre solo todos los días a las 6:17 en Bogotá (11:17 UTC), con respaldos a las 7:43 y 9:29 por si GitHub se salta el horario; solo el primero que corre hace el resumen. Cada corrida hace commit de `web/data/` y Vercel redepliega.

> Si el repo es **privado** y usas el plan Hobby de Vercel, puede que Vercel no despliegue commits hechos por el bot. Solución: Vercel → Settings → Git → Deploy Hooks → crea uno y guárdalo como secreto `VERCEL_DEPLOY_HOOK`; el workflow lo llama al final.

## Última hora

`ultima-hora.yml` corre cada 3 horas (8:00–20:00 en Bogotá). Revisa solo los titulares nuevos y publica como máximo 3 si son realmente urgentes; lo normal es que no publique nada. En la web aparecen arriba, en el bloque "Última hora". `estado/evaluados.json` evita revisar dos veces lo mismo.

## Avisos por Telegram

1. En Telegram, habla con **@BotFather** → `/newbot` → elige nombre y usuario. Te da un **token**.
2. Abre el chat con tu bot nuevo y envíale cualquier mensaje (por ejemplo "hola").
3. En el navegador abre `https://api.telegram.org/bot<TOKEN>/getUpdates` y copia el número de `"chat":{"id": ...}`.
4. En GitHub → Settings → Secrets and variables → Actions:
   - **Secrets**: `TELEGRAM_TOKEN` (el token) y `TELEGRAM_CHAT_ID` (el número).
   - **Variables** (opcional): `SITIO_URL` con la dirección de tu web en Vercel, para incluir el enlace.

Recibes un mensaje con el resumen de cada mañana y otro por cada noticia de última hora. Si faltan los secretos, simplemente no se envía nada.

## Ajustes

| Qué | Dónde |
|---|---|
| Fuentes RSS | `fuentes.txt` (bajo `[mundo]`, `[latam]`, `[tecnologia]`, `[bolsa]`) |
| Qué te interesa y qué no | `intereses.md` |
| Palabras excluidas sin gastar tokens | `EXCLUIR` en `recolectar.py` |
| Noticias por sección | `CUPOS` en `resumir.py` |
| Hora | `cron` en `.github/workflows/resumen-diario.yml` y `ultima-hora.yml` (en UTC) |
| Zona horaria de la fecha | `ZONA_HORARIA` en el workflow |

`estado/vistos.json` guarda los titulares ya procesados para no repetirlos al día siguiente.

## Costo

~120 titulares ≈ 9.000 tokens de entrada y ~3.000 de salida: una sola llamada al día, que cabe en el nivel gratuito de la API de Gemini (en ese nivel Google puede usar los datos para mejorar sus productos; aquí solo son titulares públicos). Modelo: `MODELO` en `resumir.py` (vacío = elige solo el Flash-Lite estable más reciente). El JSON de cada día guarda los tokens usados en `uso`.
