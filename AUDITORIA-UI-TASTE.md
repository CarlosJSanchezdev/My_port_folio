# Auditoría UI con `ui-taste` — My_port_folio

**Alcance:** frontend Angular 20 servido en `http://127.0.0.1:4200` contra el backend local en `:5001` (SQLite con 3 proyectos y 3 posts).
**Modo:** auditoría de solo lectura (no se modificó el producto).
**Evidencia visual validada:** [`.ui-audit/visual-evidence.json`](.ui-audit/visual-evidence.json) — `ok: true`, 43 archivos verificados.

> **Nota posterior:** este informe describe la UI anterior al rediseño. El estado actual está en [REDISENO-UI.md](REDISENO-UI.md) y la validación responsive/tipográfica en [RESPONSIVE-UI.md](RESPONSIVE-UI.md).

## 1. Cobertura

| Dimensión | Comprobado | No comprobado |
|---|---|---|
| Páginas | About, Projects, Blog, Blog detail, Contact | Rutas admin (no tienen UI) |
| Viewports | 1440×900, 768×1024, 390×844 (emulación iPhone 12), dpr 1 y 3 | 1920+, zoom 200 %, texto ampliado |
| Navegación | Menú móvil, filtros de proyectos, detalle de blog, modal de verificación | Flujo real de email (se interceptó la petición) |
| Teclado | Skip link, Tab por header/CTA, foco del modal, Escape | Screen reader real |
| Formularios | Estado inválido, mensajes inline, recuperación y submit habilitado | Envío real a backend |
| Accesibilidad | axe-core 4.12.1 en 4 páginas desktop, 4 móviles, detalle y modal | Firefox/Safari, lector de pantalla, zoom |
| Rendimiento | Vitals en dev, peso/dimensiones de imágenes, peticiones 404 | Perfil de producción en red móvil real |
| Tema | `prefers-color-scheme` y `prefers-reduced-motion` | Tema oscuro: no es una función soportada |

**Navegador:** Chromium 158 headless (agent-browser), Linux. **Build:** dev server de Angular; los datos de performance no son representativos de producción.

## 2. Veredicto rápido

**No hay hallazgos P0.** La base visual es coherente y responsive, pero el sitio pierde credibilidad por **contenido multimedia roto/obsoleto**, **detalle de blog incompleto** y **el modal de verificación no se comporta como un diálogo accesible**. Hay 8 P1, 12 P2 y 5 P3.

## 3. Hallazgos priorizados

### P1 — Materialmente visible o accesibilidad relevante

**P1-1 · Imágenes de proyectos y blog rotas (Implementation integrity / Contenido)**
- **Dónde:** Projects y Blog. `projects.component.html:20,70` y `blog.component.html:48` apuntan a `/assets/projects/app-message.png`, `comai.png`, `blog/placeholder.png`, etc.
- **Evidencia:** peticiones `404` en la red; las tarjetas muestran un bloque gris enorme con el `alt` del proyecto arriba. 10 referencias a assets inexistentes (proyectos, placeholders y `og-image`).
- **Impacto:** las dos páginas que prueban el trabajo del autor parecen rotas.
- **Corrección:** añadir las imágenes reales (16:9) o quitar el bloque de imagen; crear un fallback visual de marca, no un hueco gris.

**P1-2 · El proyecto "My Portfolio" usa una captura de una UI vieja (Implementation integrity / Theming)**
- **Dónde:** `src/assets/projects/portfolio.png` (1480×891), usado en `portfolio.config.ts:85` y `seed.py`.
- **Evidencia:** dentro de la tarjeta se ve un header morado, "Download CV" en inglés, "20+ Tecnologías" y otros datos. Introduce una tercera paleta (morado/azul) que no existe en el sitio actual.
- **Impacto:** parece una maqueta pegada; contradice la identidad y el stack actual (Angular 19 vs 20).
- **Corrección:** reemplazar por un mockup limpio o por una captura actual recortada; no usar una captura de otra versión.

**P1-3 · Fechas del blog incorrectas (Contenido)**
- **Dónde:** `blog.component.ts:81`; todas las tarjetas muestran `2026-12-02`.
- **Evidencia:** el fallback `new Date()` se usa cuando `published_at` es nulo; los seeds no lo definen.
- **Impacto:** el blog parece publicado hoy; engaña al lector y perjudica SEO.
- **Corrección:** usar `published_at` real; si falta, ocultar la fecha en vez de inventarla.

**P1-4 · Markdown literal en el artículo (Contenido)**
- **Dónde:** `blog.component.ts:9-14` (`nl2br` solo convierte saltos) y `blog.component.html:116`.
- **Evidencia:** el detalle muestra literalmente `**Standalone Components**`, `**Mejoras en el Rendimiento**`, etc.
- **Impacto:** el artículo se ve sin terminar.
- **Corrección:** renderizar Markdown de forma segura (parser + sanitizer) o guardar HTML ya saneado desde el backend.

**P1-5 · Los botones de compartir no hacen nada (Implementation integrity)**
- **Dónde:** `blog.component.html:127-129`; no hay `(click)` ni método asociado en el TS.
- **Evidencia:** los tres botones (Twitter/LinkedIn/Facebook) son decorativos.
- **Impacto:** controles muertos que erosionan confianza.
- **Corrección:** implementar `navigator.share` o URLs de intent; si no, eliminarlos.

**P1-6 · El modal de verificación no es un diálogo accesible (Accessibility)**
- **Dónde:** `verification-modal.component.html:2` (sin `role="dialog"`, `aria-modal`, `aria-labelledby`), TS sin focus trap ni Escape.
- **Evidencia reproducida:** al abrir, el foco sigue en el botón "Desbloquear" del fondo; Tab recorre los inputs del formulario detrás del overlay; Escape no cierra; no se restaura el foco.
- **Impacto:** teclado y lectores de pantalla quedan fuera de contexto y pueden interactuar con contenido oculto.
- **Corrección:** `<dialog>` nativo o CDK Dialog: foco inicial, trap, Escape, `aria-modal`, foco restaurado y cierre por overlay.

**P1-7 · Skip link roto (Accessibility)**
- **Dónde:** `src/index.html:61` apunta a `#main-content`; `app.component.html:4` no tiene ese id.
- **Evidencia reproducida:** al pulsar Enter el hash cambia pero `document.activeElement` queda en `BODY`; axe reporta "No skip link target".
- **Impacto:** usuarios de teclado no pueden saltar la navegación.
- **Corrección:** añadir `id="main-content"` (y `tabindex="-1"`) al `<main>`, o mover el ancla.

**P1-8 · Contraste insuficiente comprobado con axe (Accessibility)**
- **Dónde:** Projects `.project-category` (`projects.component.css:255-259`): `#677365` sobre `#e9ece9` = **4.18:1** (6 nodos, axe serious). Modal: email `#3b82f6` sobre blanco = **3.67:1**; hint `#94a3b8` = **2.56:1**.
- **Impacto:** texto pequeño difícil de leer para baja visión.
- **Corrección:** oscurecer el texto (p. ej. `#50594F`) o aclarar la superficie; llevar email/hint del modal a tokens de marca con ≥4.5:1.

### P2 — Fricción con workaround

- **P2-1 · Menú móvil pequeño y sin estado ARIA.** Toggle de **28×22 px** (`header.component.css:146-157`) — por debajo del mínimo WCAG 2.2 de 24×24 y del recomendado de 44; sin `aria-expanded`/`aria-controls` (`header.component.html:39`). Impacto: difícil de tocar y estado invisible para AT. Corrección: área de toque 44×44 y atributos de estado.
- **P2-2 · Detalle de blog sin URL.** `selectArticle()` mantiene `/blog` (`blog.component.ts:100-109`); no hay entrada de historial para el artículo: atrás no vuelve al listado y no se puede compartir/deep-linkear. El backend ya expone `/api/blog/<slug>` sin uso. Corrección: ruta `/blog/:slug`.
- **P2-3 · Soft 404.** `app.routes.ts:15` renderiza About para cualquier ruta desconocida con 200. Verificado con `/ruta-inexistente-xyz`: h1 "Carlos Sánchez", sin NotFound. Corrección: componente 404 y estado real en el host.
- **P2-4 · Deriva de paleta en el modal.** Usa la familia slate/blue de Tailwind (`#3b82f6`, `#2563eb`, `#94a3b8`, `#1e293b`, `#64748b`) frente a la paleta sage del resto. Rompe "un solo acento". Corrección: mapear a `--color-primary`, etc.
- **P2-5 · Emoji como iconografía.** ~58 ocurrencias de emoji (30 distintos) en plantillas, incluidos chrome de navegación (`👋💼📝📧`), footer (`💻💼🐦📧`), botones (`📨`, `🔓`, `✅`, `🔄`), FAQ y modal. Es una de las leyes anti-slop del skill. Corrección: set SVG (Lucide/Material) y reservar emoji para copy humano puntual.
- **P2-6 · Errores de formulario no anunciados.** Hay mensajes visibles y `aria-invalid`, pero no `aria-describedby`, `role="alert"` ni live region (`contact.component.html:117-158`). Corrección: asociar cada error con su input y anunciarlo.
- **P2-7 · Focus de inputs poco visible y fuera de paleta.** `outline: none` y ring `rgba(99,102,241,0.1)` (`contact.component.css:258-263`): casi invisible y azul ajeno a la marca. Corrección: ring de 2-3 px con token de marca y contraste.
- **P2-8 · `prefers-reduced-motion` ignorado.** Con reduced-motion activo, la animación sigue en `0.6s`; no hay media query. Corrección: desactivar/recortar animaciones decorativas.
- **P2-9 · Columna de contacto desbalanceada.** En 1440 la tarjeta izquierda se estira a la altura del formulario y deja ~250 px vacíos bajo el bloque de desbloqueo. Corrección: `align-self: start` o reequilibrar contenido.
- **P2-10 · Enlaces legales muertos.** "Política de Privacidad" y "Términos de Uso" son `href="#"` (`footer.component.html:66,68`). Corrección: páginas reales o quitarlos.
- **P2-11 · Imagen de perfil pesada y sin variantes.** `profile.png` = **1.7 MB**, 1086×1448, mostrada a ~280 px; sin `srcset`/WebP/AVIF ni width/height (`about.component.html:32`). LCP dev 3.17 s (no representativo, pero el payload sí). Corrección: pipeline de imágenes responsive.
- **P2-12 · Contraste en hover de enlaces.** `a:hover` usa `#96A694` sobre blanco = **2.57:1** (`styles.css:242-244`). Corrección: usar `--color-primary` oscuro también en hover.

### P3 — Pulido

- **P3-1 · Landmarks sin nombre único.** Dos `<nav>` sin `aria-label`; axe `landmark-unique` moderado en todas las páginas. Añadir "Navegación principal" / "Navegación móvil".
- **P3-2 · Categoría mal clasificada.** "React Native vs Flutter" aparece como Frontend porque `getCategoryFromTags` evalúa `react` antes de `mobile` (`blog.component.ts:90-96`).
- **P3-3 · Copy y datos inconsistentes.** "1 AÑOS DE EXPERIENCIA", "1+ PROYECTOS", 100 % satisfacción y barras de skill con porcentajes inventados; el proyecto dice Angular 19/SSR en un sitio Angular 20.
- **P3-4 · Filtros sin estado accesible.** Los botones de Projects no exponen `aria-pressed`; solo cambia la clase `.active`. Añadir estado semántico.
- **P3-5 · Tokens de tema oscuro muertos.** `styles.css:117-138` define `[data-theme="dark"]` pero nada lo activa; con `prefers-color-scheme: dark` la página sigue blanca (`data-theme` = null). O implementarlo o eliminarlo.

## 4. Patrones y cosas que conservar

- **Sistema coherente en el 90 %:** sage como acento único, radios por tokens, Poppins/Inter bien aplicados, sin mesh-gradients ni glassmorphism por todas partes.
- **Responsive real:** sin overflow horizontal en 390, 768 y 1440; grids y menú colapsan correctamente.
- **Formulario:** validación inline clara, `aria-invalid`, submit deshabilitado y recuperación verificada (errores desaparecen y el botón se habilita).
- **Estados de red:** Blog tiene reintento; Projects tiene fallback; el modal muestra error inline cuando falla la petición.
- **Accesibilidad básica:** labels de formulario, `alt` en imágenes, `aria-label` en el botón de menú y cierre del modal; foco visible por defecto en links/botones.
- **Build:** 461.49 kB inicial, dentro del budget de 600 kB.

## 5. Plan de corrección sugerido

1. **Contenido primero:** imágenes reales o slots sin imagen; reemplazar `portfolio.png`; fechas reales; Markdown renderizado; compartir funcional o eliminado.
2. **Modal:** migrar a `<dialog>`/CDK con foco inicial, trap, Escape, restauración y `aria-modal`; pasar su paleta a tokens.
3. **Blog:** ruta `/blog/:slug`, back correcto y deep link.
4. **Accesibilidad en bloque:** skip link, labels de nav, botón móvil 44×44 + `aria-expanded`, `aria-describedby`/live en errores, contraste de badges/email/hint, reduced-motion, focus ring.
5. **Sistema visual:** sustituir emoji de chrome por iconos; revisar copy y métricas; unificar modal.
6. **Performance:** optimizar `profile.png`, `srcset`, cargar fuentes con `<link>`/self-host; revisar LCP en build de producción.
7. **404 real** y enlaces legales.
8. Re-auditar con build de producción, Firefox/Safari, un dispositivo real y lector de pantalla.

## 6. Evidencia

- Receipt validado: [`.ui-audit/visual-evidence.json`](.ui-audit/visual-evidence.json)
- Desktop 1440: [About](.ui-audit/10-about-desktop-1440.png) · [Projects](.ui-audit/10-projects-desktop-1440.png) · [Blog](.ui-audit/10-blog-desktop-1440.png) · [Contact](.ui-audit/10-contact-desktop-1440.png)
- Móvil 390: [About](.ui-audit/20-about-mobile-390-small.png) · [Projects](.ui-audit/20-projects-mobile-390-small.png) · [Blog](.ui-audit/20-blog-mobile-390-small.png) · [Contact](.ui-audit/20-contact-mobile-390-small.png)
- Interacciones: [menú móvil](.ui-audit/30-mobile-menu-open.png) · [validación](.ui-audit/41-contact-validation-errors.png) · [modal](.ui-audit/51-verification-modal-desktop.png) · [detalle blog](.ui-audit/61-blog-detail-desktop.png) · [skip link](.ui-audit/40-skip-link-focus.png)
- axe: [`a11y-about-desktop-1440.json`](.ui-audit/a11y-about-desktop-1440.json), [`a11y-projects-desktop-1440.json`](.ui-audit/a11y-projects-desktop-1440.json), [`a11y-blog-desktop-1440.json`](.ui-audit/a11y-blog-desktop-1440.json), [`a11y-contact-desktop-1440.json`](.ui-audit/a11y-contact-desktop-1440.json), [`a11y-modal-desktop.json`](.ui-audit/a11y-modal-desktop.json)
- Tabla 768: [About tablet](.ui-audit/90-about-tablet-768-small.png) · [Proyectos filtrados](.ui-audit/70-projects-filter-mobile.png)

## 7. Límites de esta auditoría

- No se ejecutó en Firefox/Safari ni en un dispositivo físico; la emulación de iPhone no prueba gestos reales.
- No hubo lector de pantalla (NVDA/VoiceOver); los hallazgos de foco se basan en teclado real y árbol de accesibilidad.
- La petición de verificación se interceptó en el navegador; no se envió email real.
- Los Vitals son del dev server, no de producción; no se perfilaron frames ni red 3G.
- El tema oscuro no está soportado por el producto; no se evalúa como defecto, solo como tokens muertos.
- No se modificó código: es una auditoría read-only.
