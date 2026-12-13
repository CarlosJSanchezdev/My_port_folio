# Validación responsive y tipográfica — My_port_folio

**Método:** agent-browser 0.45.0 + Chromium 158 headless, emulación móvil/tablet, mediciones DOM/CSS, capturas y axe-core.
**Evidencia validada:** [`.ui-audit/responsive/final/visual-evidence.json`](.ui-audit/responsive/final/visual-evidence.json) — `ok: true`, 26 archivos verificados.
**Servidores:** frontend `http://127.0.0.1:4200`, backend `http://127.0.0.1:5001`.

## Resultado

La app pasa la matriz responsive y la carga tipográfica, pero la validación encontró **cuatro defectos reales que corregí durante esta pasada**:

1. **Overflow horizontal de 288 px en iPad Pro (1024 px).** El `.main` tenía `width:100%` + `margin-left:288px` dentro de un `app-root` en columna: 1024 + 288 = 1312 px. Se cambió a `width:auto` en desktop y `width:100%` solo en móvil. Ahora `scrollWidth === clientWidth` en 1024, 1100, 1280 y 1440.
2. **El texto al 200% se metía debajo de la barra fija móvil.** La barra era `position:fixed` con 64 px fijos, pero al escalar el texto la marca crecía a dos líneas y el contenido quedaba oculto. Se convirtió el header móvil en un contenedor **sticky en flujo** (barra + panel) y se quitó el padding compensatorio del `main`. El header crece con el texto y empuja el contenido.
3. **Desbordamiento de títulos largos al 200%.** La fila de Blog desbordaba 12 px por palabras largas. Se añadió `overflow-wrap` a headings y al enlace del título; ahora las cuatro rutas dan `scrollWidth === clientWidth` al 200%.
4. **El rail aparecía desde 1024 px y estrechaba el contenido.** El breakpoint estaba en 1023 px; en iPad/laptops pequeñas el rail fijo dejaba solo 736 px de contenido. Se movió a **1280 px**: de 1024 a 1279 se usa el header móvil a ancho completo (página máx. 860 px) y desde 1280 reaparece el rail.

También ajusté el breakpoint de hero/about/contact a **1100 px**: por debajo de 1101 se apila en una columna; de 1101 a 1279 el contenido usa la página de 860 px con el header móvil.

## Matriz medida

| Dispositivo / viewport | Body | H1 | Overflow | Menú |
|---|---|---|---|---|
| iPhone 15 · 393×852 (dpr 3) | Inter 16 px | Poppins 600 41.6 px | no | 48×48 |
| iPhone 16 Pro · 402×874 | Inter 16 px | Poppins 600 41.6 px | no | 48×48 |
| Pixel 9 · 412×923 | Inter 16 px | Poppins 600 41.6 px | no | 48×48 |
| Galaxy S25 · 360×800 | Inter 16 px | Poppins 600 41.6 px | no | 48×48 |
| iPad · 820×1180 | Inter 16 px | Poppins 600 49.2 px | no | barra móvil sticky |
| iPad Pro · 1024×1366 | Inter 16 px | Poppins 600 61.44 px | no | barra móvil sticky |
| Laptop pequeña · 1279×900 | Inter 16 px | Poppins 600 68 px | no | barra móvil sticky |
| Desktop · 1280×900 | Inter 16 px | Poppins 600 68 px | no | rail desktop |
| Desktop · 1440×900 | Inter 16 px | Poppins 600 68 px | no | rail desktop |
| 320×640 | Inter 16 px | Poppins 600 41.6 px, 2 líneas | no | 48×48 |
| Landscape · 852×393 | Inter 16 px | Poppins 600 41.6 px | no | barra sticky |
| iPhone 15 · texto 200% | 32 px | 83 px, 2 líneas | no | barra crece a ~87 px |

**Todas las rutas** (`/about`, `/projects`, `/blog`, `/contact`) se probaron a 320, 360, 393, 768, 1024, 1279, 1280 y 1440: `document.documentElement.scrollWidth === clientWidth` en todos los casos.

## Tipografía

- **Familias aplicadas:** body `Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif`; headings/marca `Poppins, Inter, …`. Verificado con `getComputedStyle` en UA de iPhone e iPad.
- **Carga real:** `document.fonts.status = "loaded"`; `document.fonts.check("16px Inter")` y `check("600 16px Poppins")` → `true`.
- **Pesos cargados:** Inter 400/500/600/700 y Poppins 600; Poppins 500/700 no se usaban, así que se eliminaron del `<link>` de Google Fonts.
- **Peticiones:** WOFF2 de Inter y Poppins responden **200**; `font-display: swap`; fallback del sistema declarado.
- **Escala móvil:** body 16 px, hero lede 18 px, H1 41.6 px; headings `line-height:1.15`, body `1.65`. En 320 px el H1 parte en dos líneas sin recortes.
- **Text scaling:** con root a 32 px (equivalente aproximado a 200%) no hay overflow horizontal ni solapamiento; el header crece y el menú conserva scroll.
- **CLS medido en dev:** 0.0046; LCP 2.36 s (dev server, no representativo de producción).

## Evidencia visual

- [iPhone 15 About](.ui-audit/responsive/final/iphone15-about-top.png) · [Projects](.ui-audit/responsive/final/iphone15-projects-top.png) · [Blog](.ui-audit/responsive/final/iphone15-blog-top.png) · [Contact](.ui-audit/responsive/final/iphone15-contact-top.png)
- [Galaxy S25 360](.ui-audit/responsive/final/galaxys25-about-top.png) · [320](.ui-audit/responsive/final/w320-about-top.png)
- [iPad 820](.ui-audit/responsive/final/ipad-about-top.png) · [iPad Pro 1024 con header móvil](.ui-audit/responsive/final/ipadpro-about-top.png) · [Laptop 1279](.ui-audit/responsive/final/laptop-1279-about-top.png) · [Desktop 1280](.ui-audit/responsive/final/desktop-1280-about-top.png)
- [Texto 200%](.ui-audit/responsive/final/iphone15-text200-top.png) · [Landscape](.ui-audit/responsive/final/iphone15-landscape.png) · [Menú abierto](.ui-audit/responsive/final/iphone15-menu.png)

## Accesibilidad en móvil

- axe-core: **0 violaciones** en About, Projects, Blog y Contact, tanto en iPhone 15 como en desktop. Queda 1 “incomplete” de contraste en Projects/Blog por fondos con gradiente decorativo, sin nodo fallido.
- Menú: 48×48, `aria-expanded`, `aria-controls`, panel en flujo y cierre con Escape.
- Skip link: primer Tab lo muestra; Enter enfoca `MAIN#main-content`.
- Texto al 200%: sin overflow y sin contenido oculto bajo la barra.

## Límites

- Emulación Chromium, **no** un iPhone/iPad físico; no probé Safari iOS real ni Dynamic Type del sistema.
- El 200% se simuló con `html { font-size: 32px }`, no con el ajuste de tamaño de texto del SO.
- Vitals del servidor de desarrollo; falta medir el build de producción servido.
- No se probó Firefox.

## Conclusión

No hay un fallo de tipografía: Inter/Poppins se aplican correctamente y cargan en todos los dispositivos emulados. Los defectos responsive encontrados (overflow de layout, solapamiento a 200%, títulos largos y rail demasiado pronto) quedaron corregidos y verificados. El build sigue en **425.98 kB** y `npm run build` pasa.

## Corrección final solicitada

**Avatar del sidebar centrado.** El avatar del rail estaba alineado a la izquierda; ahora usa `margin: 0 auto var(--space-4)`. Verificado a 1920×1044: avatar 112 px, centro en 143.5 px frente al centro del rail de 288 px (144 px).

![Avatar centrado](.ui-audit/responsive/center-1920-avatar.png)
