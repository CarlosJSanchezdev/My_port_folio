# Paleta y distribución de color — My_port_folio

**Skill aplicada:** [`meodai/skill.color-expert`](https://skills.sh/meodai/skill.color-expert/color-expert) (3.6K instalaciones; auditorías Gen Safe, Socket 0 alerts, Snyk Low Risk).
**Fórmula:** 60-30-10 + token graph (referencia → semántico → componente) + contraste WCAG.
**Evidencia validada:** [`.ui-audit/palette/final/visual-evidence.json`](.ui-audit/palette/final/visual-evidence.json) — `ok: true`, 14 archivos verificados.

## Paleta canónica

| Rol | Color | Hex | Token | Uso |
|---|---|---:|---|---|
| 60 % dominante | Luminoso Canario | `#ECEBE5` | `--canvas` | Fondo principal y campo de lectura |
| 60 % superficie | — | `#FFFEFA` | `--surface` | Tarjetas, formularios y overlays; casi blanco para separar por luz |
| 30 % estructura | Intereso Plata | `#20251F` | `--rail`, `--ink` | Rail, titulares, texto fuerte |
| 10 % acento | Discreto Grafito | `#4D554A` | `--accent`, `--ink-soft` | CTAs, enlaces, filtros, texto secundario |
| Semántico | Vibrante Rubí | `#A6362C` | `--danger` | Errores de formulario, notas de error |
| Semántico | Vibrante Mandarina | `#8A5A12` | `--warning` | Avisos; reservado, sin superficies grandes |

El acento es **monocromático con el rail**: `#20251F`, `#4D554A` y la antigua sage comparten la misma familia de tono (~140° en OKLCH). Se eliminó la sage `#5F705C` porque no pertenece a la paleta entregada.

## Distribución 60-30-10

- **60 %:** `#ECEBE5` como campo dominante; `#FFFEFA` se usa como superficie de tarjetas para que la separación venga de la luz, no de bordes fuertes.
- **30 %:** `#20251F` en rail, titulares y estructura; la fotografía oscura del hero también suma a esa masa visual.
- **10 %:** `#4D554A` en controles, enlaces y texto secundario; no se usa como fondo de bloques grandes.
- **<1 %:** `#A6362C` y `#8A5A12` solo en estados semánticos. No son decorativos ni compiten con los CTAs.

Medición aproximada sobre las capturas finales:

| Vista | `#ECEBE5` | `#FFFEFA` | `#20251F` | `#4D554A` | Otros (foto/antialias) |
|---|---:|---:|---:|---:|---:|
| About desktop | 59.4 % | 7.9 % | 9.7 % | 0.2 % | 22.8 % |
| Contact desktop | 45.7 % | 33.0 % | 14.9 % | 0.2 % | 6.1 % |
| About móvil | 58.0 % | 0.2 % | 7.8 % | 0.2 % | 33.7 % |

La regla es una **guía de jerarquía**, no una cuota pixel-perfect: las páginas con formularios suben la superficie clara y la foto oscura del hero aporta al 30 % de estructura. El grafito ocupa poca área porque su función es acentuar controles y texto, no llenar bloques.

## Tokens derivados

Para no introducir colores nuevos a mano, las variantes se derivan de la paleta con `color-mix(in oklab, …)`:

```css
--canvas-soft:   color-mix(in oklab, var(--canvas) 96%, var(--rail));
--surface-muted: color-mix(in oklab, var(--surface) 60%, var(--canvas));
--rail-soft:     color-mix(in oklab, var(--rail) 92%, var(--canvas));
--rail-line:     color-mix(in oklab, var(--rail) 80%, var(--canvas));
--ink-muted:     color-mix(in oklab, var(--ink-soft) 85%, var(--canvas));
--ink-inverse-muted: color-mix(in oklab, var(--canvas) 70%, var(--rail));
--accent-dark:   color-mix(in oklab, var(--accent) 78%, var(--rail));
--accent-soft:   color-mix(in oklab, var(--accent) 12%, var(--surface));
--danger-soft:   color-mix(in oklab, var(--danger) 10%, var(--surface));
--warning-soft:  color-mix(in oklab, var(--warning) 10%, var(--surface));
```

También se sustituyeron los verdes hardcodeados del header (`#9cba8f`) por `--ink-inverse`, el hover blanco por `--surface` y el fondo de error del modal por `--danger-soft`.

## Contraste

| Par | Ratio | Estado |
|---|---:|---|
| `#20251F` sobre `#ECEBE5` | 13.06:1 | AAA |
| `#4D554A` sobre `#ECEBE5` | 6.48:1 | AAA |
| `#FFFEFA` sobre `#4D554A` | 7.67:1 | AAA |
| `#ECEBE5` sobre `#4D554A` | 6.48:1 | AA/AAA |
| `#A6362C` sobre `#ECEBE5` | 5.52:1 | AA |
| `#8A5A12` sobre `#ECEBE5` | 4.95:1 | AA |
| `--ink-muted` aprox. sobre canvas | 4.68:1 | AA |

**axe-core:** 0 violaciones en About, Projects, Blog y Contact, desktop y móvil. Queda 1 “incomplete” de contraste en Projects/Blog por los degradados de portada, sin nodo fallido.

## Evidencia

- [About desktop](.ui-audit/palette/final/desktop-about.png) · [Projects](.ui-audit/palette/final/desktop-projects.png) · [Blog](.ui-audit/palette/final/desktop-blog.png) · [Contact](.ui-audit/palette/final/desktop-contact.png)
- [About móvil](.ui-audit/palette/final/mobile-about-top.png) · [Errores con rubí](.ui-audit/palette/final/desktop-contact-errors.png) · [Menú móvil](.ui-audit/palette/final/mobile-menu.png)

## Límites

- La proporción 60-30-10 se estima a partir de capturas; no es una medición de área en vivo.
- `#FFFEFA` se conserva como superficie de tarjetas por decisión explícita: es un casi-blanco de la misma familia, no un color de marca nuevo.
- Rubí y mandarina están reservados a estados semánticos; no se usan como decoración.
- No hay modo oscuro ni se probó Safari/iOS real; `color-mix()` requiere un navegador moderno.
