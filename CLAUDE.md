# Agente de noticias (resumen diario)

- `recolectar.py` (0 tokens) → `salida/titulares.json`. `resumir.py` (1 llamada a Gemini Flash-Lite) → `web/data/AAAA-MM-DD.json` + `web/data/index.json`. `ultima_hora.py` (cada 3 h) agrega solo lo urgente al mismo archivo.
- `web/` es un sitio estático (HTML/CSS/JS sin build) desplegado en Vercel. Corre diario con `.github/workflows/resumen-diario.yml`.
- Fuentes en `fuentes.txt`, criterio en `intereses.md`. No usar WebFetch/WebSearch: el agente solo trabaja con los titulares ya descargados.
