Tu resumen diario tiene una estructura muy limpia y directa, pero al ser un feed de lectura con bastante texto (titulares, resúmenes, fuentes y etiquetas), un fondo blanco puro con gris neutro y una sola familia tipográfica puede cansar la vista en sesiones largas.

Aquí tienes una propuesta pensada específicamente para **lectura prolongada, escaneo rápido de noticias y claridad editorial** en un tablero de resumen diario.

---

## 1. Paleta de colores (Editorial cálido de alta legibilidad)

En lugar de blanco puro (`#FFFFFF`) que genera fatiga visual y negro puro (`#000000`) que produce _halación_ (vibración óptica en pantallas), esta paleta usa un **marfil suave** para el fondo y un **carbón profundo** para el texto, reservando el color para dar jerarquía real a categorías, filtros y fuentes.

| Rol en la interfaz                        | Hex                   | Uso recomendado                                                                        |
| ----------------------------------------- | --------------------- | -------------------------------------------------------------------------------------- |
| **Fondo principal**                       | `#FAF9F6`             | Lienzo general de lectura (reduce el resplandor respecto al blanco puro).              |
| **Superficie / Tarjetas / Input**         | `#FFFFFF`             | Caja de búsqueda, selector de fecha y paneles destacados (con borde sutil).            |
| **Fondo sutil / Chips inactivos**         | `#F2EFE9`             | Píldoras de filtro sin seleccionar (`Mundo 6`, `Tecnología 5`) y áreas secundarias.    |
| **Texto principal (cuerpo)**              | `#1C1B18`             | Resúmenes de noticias y texto largo (contraste alto y cómodo sin ser negro duro).      |
| **Texto secundario**                      | `#5C5850`             | Placeholders, fechas, subtítulos y metadatos auxiliares.                               |
| **Acento primario (categoría / activo)**  | `#1E4D3B`             | Filtro activo (`Bolsa EE.UU. 5`), categoría de sección y elementos clave.              |
| **Texto sobre acento primario**           | `#FFFFFF`             | Etiqueta o texto dentro del botón/chip activo.                                         |
| **Acento secundario (enlaces / fuentes)** | `#1D4ED8`             | Nombres de medios (`Bloomberg`, `MarketWatch`, `Reuters`, `CNBC`) al pasar o destacar. |
| **Etiquetas / Tags**                      | `#E8ECEF` / `#334155` | Chips de temas (`Fed`, `Wall Street`, `Broadcom`, `Inteligencia Artificial`).          |
| **Bordes y divisores**                    | `#E4E0D8`             | Líneas divisorias suaves entre bloques y bordes de inputs/chips.                       |

> **Tip de escaneo visual:** Mantén el chip activo (`Bolsa EE.UU. 5`) y el encabezado de categoría (`BOLSA EE.UU.`) en el mismo color acento (`#1E4D3B`) para que el ojo conecte de inmediato el filtro seleccionado con las noticias mostradas.

---

## 2. Combinación tipográfica (Fonts)

Para un agregador o resumen de noticias, la mejor fórmula es combinar una **sans-serif geométrica o humanista muy nítida** para interfaz, fechas, filtros y resúmenes, con una **serif editorial** para los titulares (o mantener una sans-serif muy bien escalada si prefieres una estética más técnica/moderna).

### Opción A: Editorial moderna (Recomendada para lectura de noticias)

- **Titulares de noticia (`h2` / `h3`) y título principal:** `Newsreader` o `Source Serif 4` — Aportan autoridad periodística y distinguen cada noticia de un vistazo.
- **Cuerpo de resumen, buscador, filtros y etiquetas:** `Plus Jakarta Sans` o `Inter` — Excelente legibilidad en tamaños pequeños y medianos, con números tabulares limpios para fechas y contadores (`22`, `6`, `5`).

### Opción B: Limpia y técnica (Si prefieres todo sin remates)

- **Titulares y navegación:** `Plus Jakarta Sans` (peso `600` o `700`).
- **Cuerpo y metadatos:** `Inter` (peso `400` y `500`).

---

## 3. Escala tipográfica y ritmo de lectura

Pequeños ajustes de tamaño y espaciado hacen una gran diferencia al leer noticia tras noticia:

- **Título (`Resumen diario`):** `1.75rem` – `2rem` (`28px–32px`), `line-height: 1.2`, peso `700`.
- **Encabezado de sección (`BOLSA EE.UU.`):** `0.75rem` (`12px`), mayúsculas, `letter-spacing: 0.08em`, peso `700`.
- **Titular de cada noticia:** `1.1875rem` – `1.25rem` (`19px–20px`), `line-height: 1.35`, peso `600`–`700`, con margen inferior de `6px–8px`.
- **Párrafo de resumen:** `1rem` (`16px`), `line-height: 1.65` (clave para que las líneas no se aprieten en párrafos de 3–4 renglones), con ancho de columna ideal entre **`65ch` y `72ch**` para evitar que el ojo se pierda al saltar de línea.
- **Fuentes y etiquetas:** `0.8125rem` (`13px`), `line-height: 1.4`, separadas con un poco más de aire (`margin-top: 10px`) para no competir visualmente con el cuerpo del resumen.
- **Separación entre noticias:** `24px–32px` de espacio vertical o una línea divisoria `#E4E0D8` para separar claramente cada bloque informativo.

---

## 4. Variables CSS listas para probar

Si usas CSS o Tailwind, puedes probar estos valores directamente:

```css
:root {
  --bg-page: #faf9f6;
  --bg-surface: #ffffff;
  --bg-muted: #f2efe9;
  --text-primary: #1c1b18;
  --text-secondary: #5c5850;
  --accent-primary: #1e4d3b;
  --accent-link: #1d4ed8;
  --border-subtle: #e4e0d8;
  --tag-bg: #eceae4;
  --tag-text: #3a3732;

  --font-display: "Newsreader", Georgia, serif;
  --font-sans: "Inter", -apple-system, BlinkMacSystemFont, sans-serif;
}

body {
  background-color: var(--bg-page);
  color: var(--text-primary);
  font-family: var(--font-sans);
  font-size: 16px;
  line-height: 1.65;
}
```
