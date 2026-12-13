# Rediseño UI — My_port_folio

**Fecha:** 2026-12-04 · **Modo:** implementación sobre Angular 20 existente; base entregada en el commit `69434cc`.
**Referencia:** HTML de iPortfolio (BootstrapMade) aportado por el usuario como dirección, y auditoría previa [AUDITORIA-UI-TASTE.md](AUDITORIA-UI-TASTE.md).
**Paleta vigente y evidencia:** [PALETA-UI.md](PALETA-UI.md).

## Decisión

No se reemplazó Angular por el template. Se tomó **la estructura útil** del iPortfolio (rail de identidad persistente, navegación vertical, contenido claro con secciones) y se descartó su implementación: placeholders “Alex Smith”, lorem ipsum, formulario PHP, dropdowns muertos, iconos sin nombre accesible, filtros `<li>`, carrusel automático y animaciones sin `prefers-reduced-motion`.

Se conservaron blog, contacto, auth JWT, proyectos desde API y el despliegue actual. **Cero dependencias nuevas.**

> No hubo herramienta de generación de imágenes disponible. El objetivo visual se construyó desde el HTML de referencia y la identidad existente; la comparación es contra el baseline auditado, **no** un 1:1 de una imagen generada.

## Contrato de dirección

- **Tesis:** portafolio editorial y tranquilo; el trabajo y la información mandan, no los efectos.
- **Mundo visual:** 60 % Luminoso Canario (`#ECEBE5`) + superficies `#FFFEFA`, 30 % Intereso Plata (`#20251F`) en rail/estructura y 10 % Discreto Grafito (`#4D554A`) como acento; Rubí (`#A6362C`) y Mandarina (`#8A5A12`) solo semánticos. Detalle en [PALETA-UI.md](PALETA-UI.md). Poppins para display, Inter para lectura; hairlines, radios 6/10/14 y sombras solo en overlays.
- **Primer viewport:** identidad fija en desktop, nombre/rol/propuesta, dos CTAs y tres datos reales; en móvil barra superior de 64 px con menú de 48×48.
- **Navegación:** sidebar desktop desde 1280 px, header móvil sticky en 1024–1279 y móvil, panel con `aria-expanded`/`aria-controls`, cierre con Escape y foco visible.
- **Autoridad:** reemplazo visual autorizado por el usuario; se preservan contratos de datos, rutas y auth.

## Qué cambió

### Shell y navegación
- Nuevo [header.component.html](src/app/header/header.component.html): `<aside>` de identidad + `<nav aria-label="Secciones del portafolio">`; en móvil barra sticky + panel desplegable en flujo.
- Avatar de 112 px centrado horizontalmente dentro del rail.
- Eliminados los emoji del chrome; navegación solo con texto y estados.
- Menú móvil de **48×48 px**, `aria-expanded` dinámico y cierre con Escape ([header.component.ts](src/app/header/header.component.ts)).
- Skip link movido al shell Angular y con foco explícito a `main#main-content`.
- Footer reducido a una línea; sin enlaces legales muertos.

### Páginas
- **About:** hero editorial, datos reales (`1 año`, `10+ tecnologías`, `Remoto`), stack como chips (sin barras de porcentajes inventados), bio y principios de trabajo. Imagen de perfil optimizada a WebP de **17 KB** (antes PNG de 1,7 MB).
- **Projects:** un solo grid con filtros accesibles (`aria-pressed`), portadas tipográficas de marca para proyectos sin captura y captura actual para “My Portfolio”. Se eliminaron los 404 de imágenes y la captura de la UI vieja morada.
- **Blog:** lista editorial sin imágenes rotas, fechas reales (`15/10/05 ene 2025`), categoría corregida (React Native → Mobile) y filtros accesibles.
- **Detalle de blog:** nueva ruta `/blog/:slug` ([blog-detail.component.ts](src/app/blog/blog-detail.component.ts)), Markdown renderizado de forma segura, “Copiar enlace” funcional y sin botones de compartir muertos.
- **Contact:** dos columnas alineadas arriba, formulario con labels/ids/autocomplete, errores `aria-describedby` + `role="alert"`, panel de contacto directo y modal de verificación accesible.
- **404:** componente propio en vez de renderizar About ([not-found.component.ts](src/app/not-found/not-found.component.ts)).

### Accesibilidad
| Antes | Ahora |
|---|---|
| Skip link sin destino | Enfoca `MAIN#main-content` |
| 2 `<nav>` sin nombre | `aria-label` en ambas navegaciones |
| Botón móvil 28×22 y sin estado | 48×48 + `aria-expanded`/`aria-controls` |
| Modal sin rol, foco detrás, Escape no cierra | `role=dialog`, `aria-modal`, foco inicial, trap, Escape y foco restaurado |
| Errores de formulario no asociados | `aria-invalid`, `aria-describedby`, `role="alert"` |
| Contraste 4.18/3.67/2.56 | 0 violaciones axe en las páginas medidas |
| `prefers-reduced-motion` ignorado | media query global que reduce animaciones/transiciones |
| Emoji como iconografía | 0 emoji en plantillas |

### Contenido y datos
- Se actualizó el proyecto “My Portfolio” a Angular 20 y se reemplazó su captura por una del rediseño.
- `seed_local.py` y la BD local reciben fechas reales del blog; `seed.py`/`seed_local.py` ya no apuntan a imágenes inexistentes.
- Eliminado `og-image.png` inexistente y metadatos duplicados de `AppComponent`.

### Rendimiento
- Bundle de producción: **425.98 kB** inicial (antes 461.49 kB), estilos 7.73 kB.
- Fuentes cargadas con `<link>` en vez de `@import` bloqueante.
- `profile-720.webp` 720×960, 17 KB, con `width`/`height`; imagen de proyectos comprimida.
- Sin nuevas dependencias (Bootstrap/AOS/Swiper/Isotope **no** se instalaron).

## Verificación

- `npm run build`: OK, 425.98 kB.
- **axe-core 4.12.1:** 0 violaciones en About, Projects, Blog, Contact, Blog detail, modal, desktop y móvil. Queda 1 “incomplete” de color-contrast en Projects/Blog por fondos con gradiente decorativo, sin nodo fallido.
- Flujos ejercitados: skip link (Tab/Enter → `MAIN`), menú móvil (48×48, ARIA, Escape), filtros Projects/Blog, formulario inválido → recuperación (`aria-describedby`, 0 errores), modal (foco inicial, trap, Escape, foco restaurado), blog detail (ruta, Markdown, copiar enlace), 404.
- Capturas: [desktop About](.ui-audit/redesign/final/desktop-about.png), [Projects](.ui-audit/redesign/final/desktop-projects.png), [Blog](.ui-audit/redesign/final/desktop-blog.png), [Contact](.ui-audit/redesign/final/desktop-contact.png), [Blog detail](.ui-audit/redesign/final/desktop-blog-detail.png), [modal](.ui-audit/redesign/final/desktop-modal.png), [404](.ui-audit/redesign/final/desktop-404.png), [móvil About](.ui-audit/redesign/final/mobile-about.png), [menú móvil](.ui-audit/redesign/final/mobile-menu.png).

## Validación responsive

La pasada de validación en dispositivos y tipografía está en [RESPONSIVE-UI.md](RESPONSIVE-UI.md).

## Pendientes / límites honestos

1. **404 HTTP real:** el componente existe, pero el hosting estático (Vercel rewrite) sigue devolviendo 200; para un 404 semántico hace falta configuración de host o SSR.
2. **Comai y App Message** usan portadas tipográficas; faltan capturas reales de esos productos.
3. **Datos de producción:** la BD de Supabase conserva textos/imágenes viejas del proyecto; hay que actualizarla o correr los seeds actualizados. La BD local ya está corregida.
4. No se probó Firefox/Safari, dispositivo físico ni lector de pantalla. No se envió email real ni mensaje de contacto.
5. No hay UI de administración para blog/mensajes; sigue siendo API.
6. El rediseño base quedó en el commit `69434cc`; la paleta 60-30-10 se refinó después y está documentada en [PALETA-UI.md](PALETA-UI.md). Los servidores locales (`:5001` backend, `:4200` frontend) están levantados para revisión.
