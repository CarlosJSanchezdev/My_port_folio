# MyPortFolio - Carlos Sánchez

Portafolio personal: Angular 20 (SPA estático) + Flask API + PostgreSQL en Supabase.
Frontend en Vercel, backend en Render.

## Tech Stack

| Capa | Tecnología |
|------|------------|
| Frontend | Angular 20 (SPA estático) |
| Backend | Flask + SQLAlchemy |
| Base de datos | SQLite en local · PostgreSQL (Supabase) en producción |
| Emails | Resend API |
| Auth | JWT en cookie `httpOnly` (niveles 1/2/3) |
| Hosting | Vercel (frontend), Render (backend) |

## Requisitos

- Node.js 20+ y npm
- Python 3.10+ (probado con 3.12)

## Backend — desarrollo local

```bash
cd backend

# 1. Entorno virtual e dependencias
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 2. Configuración local (ignorada por git)
cp .env.example .env.local
# Edita .env.local: SECRET_KEY, RESEND_API_KEY y, para local:
#   DATABASE_URL=sqlite:///portfolio_local.db
#   ADMIN_EMAILS=cjsatlas@hotmail.com
#   AUTH_COOKIE_SECURE=false
#   AUTH_COOKIE_SAMESITE=Lax

# 3. Datos de demo (OPCIONAL: seed_local.py borra y recrea las tablas locales)
python seed_local.py
python seed_owner_info.py

# 4. Arrancar la API en http://localhost:5001
python run_local.py
```

> No uses `flask run`: el proyecto no define `FLASK_APP`/`app.py`. El entrypoint
> local es `run_local.py`; el de producción es `run.py` (app `run:app` para Gunicorn).

`run_local.py` carga `backend/.env.local` con prioridad y muestra la BD real a la
que se conecta (sin credenciales). Si `DATABASE_URL` apunta a una BD remota, avisa:
los seeds pueden modificarla.

### Tests backend

```bash
cd backend
source .venv/bin/activate
python -m pytest          # suite actual: 24 tests
```

## Frontend — desarrollo local

```bash
npm ci                    # instala exactamente package-lock.json
npm start                 # http://localhost:4200
```

El frontend apunta a `http://localhost:5001/api` en
[`src/environments/environment.ts`](src/environments/environment.ts).
El backend debe estar corriendo para proyectos, blog, contacto y auth.

### Rutas y shell

| Ruta | Contenido |
|---|---|
| `/about` | Perfil, stack, bio y principios de trabajo |
| `/projects` | Proyectos desde la API con filtros por categoría |
| `/blog` | Listado de artículos con filtros |
| `/blog/:slug` | Detalle del artículo, contenido renderizado y enlace copiable |
| `/contact` | Datos directos, formulario y verificación de email |
| `**` | Página 404 propia |

El shell usa un rail de identidad fijo en desktop y una barra superior sticky con
menú desplegable en móvil. El rail incluye avatar, nombre, navegación y redes.
Breakpoints principales: rail desde **1280 px**; de 1024 a 1279 px se usa el
header móvil a ancho completo; hero/apartados a una columna por debajo de
1100 px; móvil a partir de 640 px.

### Accesibilidad y responsive

- Skip link, landmarks con nombre, foco visible, `prefers-reduced-motion` y
  contraste revisado.
- Modal de verificación con `role="dialog"`, foco inicial, focus trap, Escape y
  restauración de foco.
- Formularios con `aria-invalid`, `aria-describedby`, `role="alert"` y
  autocomplete.
- Validado con agent-browser en 320, 360, 393, 402, 412, 768, 820, 1024, 1279,
  1280 y 1440 px, landscape y texto al 200 %; axe-core sin violaciones en las
  páginas medidas. Evidencia y límites en
  [`RESPONSIVE-UI.md`](RESPONSIVE-UI.md).
- Tipografía: Inter para lectura (400/500/600/700) y Poppins 600 para display.

### Build y tests

```bash
npm run build             # genera dist/my-port-folio/browser
```

`ng test` (Karma) requiere Chrome instalado; hoy el repo no tiene specs de
frontend (pendiente, Fase 4 del plan de mejora). El build de producción actual
ronda **425 kB** iniciales.


## Autenticación y niveles

| Nivel | Significado | Acceso |
|------:|-------------|--------|
| 1 | Público | Proyectos, blog, formulario de contacto |
| 2 | Email verificado | Teléfono, WhatsApp, horario y CV |
| 3 | Propietario/admin (`ADMIN_EMAILS`) | Además: escribir proyectos/blog y leer mensajes |

El login es por código de 6 caracteres alfanuméricos enviado con Resend. El JWT
viaja en una cookie `httpOnly`; no se usa `localStorage` para autenticar.

## Variables de entorno backend

Copia [`backend/.env.example`](backend/.env.example). Claves principales:

```
SECRET_KEY=...
JWT_SECRET_KEY=...            # opcional; si falta usa SECRET_KEY
DATABASE_URL=...              # sqlite:///portfolio_local.db en local
FRONTEND_URL=...              # CORS: dominio del frontend
ADMIN_EMAILS=...              # emails separados por coma
AUTH_COOKIE_SECURE=false      # true en producción cross-site
AUTH_COOKIE_SAMESITE=Lax      # None en producción cross-site
RESEND_API_KEY=...
```

`.env.local` y cualquier `backend/env_*` están ignorados por git. Nunca subas
credenciales. Si una `DATABASE_URL` de Supabase deja de existir, el arranque falla
con `tenant/user ... not found`: cambia a SQLite en local.

## Base de datos

- **Local:** `backend/instance/portfolio_local.db` (SQLite). Se crea al arrancar.
- **Producción:** PostgreSQL (Supabase) vía `DATABASE_URL` en Render.
- `seed_local.py` solo para local (hace `drop_all/create_all`); no ejecutarlo contra Supabase.
- `seed_owner_info.py` reemplaza la tabla `owner_info`; úsalo también al cambiar los niveles.

## Despliegue

### Frontend (Vercel)

- Build command: `npm run build`
- Output directory: `dist/my-port-folio/browser`
- Rewrites SPA en [`vercel.json`](vercel.json)

### Backend (Render)

- Start command: `gunicorn run:app`
- Variables: `SECRET_KEY`, `DATABASE_URL`, `RESEND_API_KEY`, `RESEND_SENDER_EMAIL`,
  `FRONTEND_URL`, `CORS_ORIGINS`, `PORTFOLIO_URL`, `ADMIN_EMAILS`,
  `AUTH_COOKIE_SECURE=true`, `AUTH_COOKIE_SAMESITE=None`
- CORS se configura con `FRONTEND_URL`/`CORS_ORIGINS` (allowlist, sin comodines).
  `CORS_ORIGINS` tiene prioridad y debe listar el dominio **real** de Vercel; si se
  define, `FRONTEND_URL` no alcanza para CORS. En este proyecto el frontend actual
  es `https://carlosjsanchez.vercel.app`; el dominio antiguo
  `https://carlosjsanchezdev.vercel.app` puede mantenerse en la lista mientras
  siga activo. Ejemplo de allowlist:
  `CORS_ORIGINS=https://carlosjsanchez.vercel.app,https://carlosjsanchezdev.vercel.app`
- `RESEND_SENDER_EMAIL` debe usar un dominio verificado en Resend; con
  `onboarding@resend.dev` solo se puede enviar al email dueño de la cuenta.

Comprobación rápida de CORS en producción (debe devolver
`access-control-allow-origin` en la respuesta **GET**, no solo en el `OPTIONS`):

```bash
curl -sS -D - -o /dev/null \
  -H "Origin: https://carlosjsanchez.vercel.app" \
  https://my-port-folio-n6vb.onrender.com/api/projects/ \
  | grep -i "access-control-allow-origin"
```

## Solución de problemas

| Síntoma | Causa / solución |
|---|---|
| `SECRET_KEY y JWT_SECRET_KEY son obligatorios` | Falta `.env.local` o la variable; revisa la sección de configuración. |
| `tenant/user ... not found` | `DATABASE_URL` de Supabase obsoleta; usa SQLite local. En Render actualiza el connection string al proyecto Supabase vigente. |
| `Address already in use` en 5001 | Otro backend levantado: ciérralo o usa `PORT=5002 python run_local.py` (y ajusta `environment.ts`). |
| Error CORS desde el frontend | Añade `http://localhost:4200` a `FRONTEND_URL`/`CORS_ORIGINS` o revisa la cookie (`SameSite=Lax` en local). En producción agrega el dominio real de Vercel a `CORS_ORIGINS` y verifica el GET con `curl`; un `OPTIONS` 200 no basta. |
| El frontend de Vercel no carga datos, pero Render muestra `GET ... 200` | El navegador está bloqueando la respuesta por CORS: falta `Access-Control-Allow-Origin` para el origen real de Vercel. Corrige `CORS_ORIGINS` en Render y redeploy. |
| `request-verification` devuelve 500 con Resend 403 | Resend está en modo test con `onboarding@resend.dev`: solo permite enviar a `cjsatlas@hotmail.com`. Verifica un dominio en Resend y cambia `RESEND_SENDER_EMAIL` (o prueba solo con tu propio email). |
| Los proyectos/blog aparecen vacíos | Ejecuta `python seed_local.py` en local (destructivo) o revisa la BD. |

## Funcionalidades

- Blog y proyectos servidos desde la base de datos, con detalle por slug
- Formulario de contacto con almacenamiento en BD
- Verificación por email con Resend (código de 6 caracteres alfanuméricos)
- Endpoints de administración protegidos por JWT (sin UI todavía)
- Diseño responsive con rail desktop, header móvil sticky y página 404 propia
- Página de proyecto con portadas de respaldo cuando falta la imagen

## Documentación del proyecto

| Documento | Contenido |
|---|---|
| [`AUDITORIA-UB-MODE.md`](AUDITORIA-UB-MODE.md) | Auditoría técnica y plan de mejora por fases |
| [`AUDITORIA-UI-TASTE.md`](AUDITORIA-UI-TASTE.md) | Auditoría UI previa al rediseño |
| [`REDISENO-UI.md`](REDISENO-UI.md) | Rediseño implementado: shell, páginas, accesibilidad y evidencia |
| [`PALETA-UI.md`](PALETA-UI.md) | Paleta canónica, distribución 60-30-10, tokens y contraste |
| [`RESPONSIVE-UI.md`](RESPONSIVE-UI.md) | Validación responsive y tipográfica en móvil/tablet |
