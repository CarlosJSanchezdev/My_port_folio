# Auditoría del portafolio bajo los principios `ub-mode`

**Alcance:** `master` @ `3cd4df5` (2026-07-23). Frontend Angular 20 + backend Flask.
**Método:** lectura completa del código versionado (17 endpoints, 7 modelos, 5 servicios Angular, 8 componentes + 1 pipe), `git status/log/stash`, `py_compile` del backend, comparación de assets y de contratos API. No se ejecutó build ni tests: `node_modules` y el entorno virtual de Python no están instalados en el checkout.
**Limitación importante:** no hay ni un test en el repositorio. Por eso no se pueden calcular CRAP real, mutantes ni cobertura; lo que sigue son métricas estáticas (complejidad ciclomática vía AST) y evidencia verificable por lectura.

---

## 1. Resumen ejecutivo

| Área | Estado | Riesgo |
|---|---|---|
| Seguridad de la API | 🔴 6 endpoints sensibles sin autenticación; CORS/preflight permisivo con credenciales | Crítico |
| Privacidad de datos "premium" | 🔴 El teléfono y el email viajan en el bundle público; la verificación "premium" se guarda en `localStorage` | Crítico |
| Autenticación | 🟠 Dos mecanismos incompatibles (JWT en cookie + sesión Flask). El CV protegido depende de una sesión que **nunca se escribe** → siempre 401 | Alto |
| Integridad de datos | 🟠 `db.create_all()` + migración rota + seeds con `drop_all()`; `ContactMessage.read` no existe en el modelo | Alto |
| Verificación por email | 🟠 Contador de intentos inefectivo, código con `random` (no `secrets`), dos implementaciones de email con expiraciones distintas | Alto |
| Calidad / tests | 🔴 0 tests, 0 linter, 0 CI, 0 gate de verificación | Crítico para `ub-mode` |
| Deuda / ruido | 🟠 258 líneas Python muertas, 2 fuentes de verdad para proyectos, remanentes de SSR, 9 assets referenciados que no existen | Medio |
| Higiene del repo | 🟠 `backend/env_localnuevo` tiene credenciales reales y **no** está en `.gitignore`; 4 stashes y 3 ramas divergentes | Alto |

**Diagnóstico de premisa (Attack the Premise):** el proyecto asume que *el estado de acceso puede vivir en varios sitios a la vez* (JWT, sesión Flask, `localStorage`, config estática y BD). Cuatro actores deciden lo mismo y cada uno decide distinto. Mientras esa asignación no se elimine, cualquier arreglo de acceso premium/CV va a fallar en otro de los cuatro. **La corrección raíz es una sola fuente de verdad: JWT firmado en cookie `httpOnly` + rol/`access_level` persistido en BD.**

---

## 2. Falencias por severidad

### P0 — Seguridad y datos

**P0.1 · Escrituras y lecturas sensibles sin autenticación**
- `POST /api/projects/` (`backend/app/routes/projects.py:35`), `PUT`/`DELETE /api/projects/<id>` (`:88`, `:120`), `POST /api/blog/` (`backend/app/routes/blog.py:37`) son públicos: cualquiera puede crear, editar o borrar contenido.
- `GET /api/contact/` (`backend/app/routes/contact.py:53`) expone **todos** los mensajes (nombre, email, texto) sin auth ni paginación. `PUT /api/contact/<id>/read` (`:68`) también es público.
- **Evidencia de 500:** `contact.py:72` hace `message.read = True`, pero `backend/app/models/contact.py` no declara la columna `read`. La operación revienta con `AttributeError` → 500 y, además, devuelve `str(e)` al cliente.
- **Impacto:** manipulación de portafolio/blog y fuga de PII de terceros. Es la falencia más grave del backend.

**P0.2 · El "contenido premium" no está protegido**
- `src/app/config/portfolio.config.ts:7-8` incluye `email` y `phone` en el bundle cliente; el build de `dist/` confirma que ambos quedan embebidos. El footer además publica `mailto:cjsatlas@hotmail.com` (`src/app/footer/footer.component.html:25`).
- `src/app/contact/contact.component.ts:29-32,70-118` guarda `portfolio_verified=true` en `localStorage` como si fuera autenticación. Ese flag no lo valida ningún servidor y la señal `isVerified` ni siquiera se usa en la plantilla: es estado muerto e inseguro.
- El backend crea a **cualquier** usuario verificado con `access_level = 3` (`backend/app/routes/auth.py:145`), mientras `User` documenta 3 = LinkedIn/premium (`backend/app/models/user.py:18`). Resultado: el gating de `owner_info` no distingue verificado de propietario.
- `backend/seed_owner_info.py:30-36` marca email y ubicación como nivel 3, contradictorio con la privacidad declarada.

**P0.3 · CORS/CSRF permisivo con cookies**
- `backend/app/__init__.py:67-77`: el preflight manual responde `Access-Control-Allow-Origin` **ecohando cualquier `Origin`** y `Allow-Credentials: true`. Con `auth_token` en cookie `SameSite=None` (`auth.py:171-172`), cualquier sitio puede invocar `logout`, `verify-code` u `owner-info` con las credenciales de la víctima.
- Se duplica lo que Flask-CORS ya hace (`__init__.py:39-55`) con una política distinta y más laxa. No hay token CSRF.

**P0.4 · Migraciones y esquema inconsistentes**
- `db.create_all()` en el factory (`backend/app/__init__.py:165-166`) crea/actualiza tablas al arrancar, ignorando Alembic.
- La única migración (`backend/migrations/versions/7a932ed594cf_add_authentication_tables.py:21-25`) no crea el esquema base: asume que `contact_messages` y `users` ya existen y les agrega `user_id`, `verification_level`, `verified_email` y una FK… columnas que el modelo actual ya no tiene. Hoy "funciona" solo porque `create_all()` crea las tablas antes de que Alembic corra; el esquema resultante queda con columnas fantasma. **Al retirar `create_all` (como exige la práctica), `flask db upgrade` falla en una BD vacía.**
- `backend/app/seed.py:14-15` y `seed_local.py:21-22` hacen `drop_all(); create_all()`: destructivo y no idempotente. `seed_owner_info.py:19` borra toda la tabla en cada ejecución.

**P0.5 · CV protegido con una sesión que nunca se escribe**
- `backend/app/routes/protected.py:10` exige `session.get('user_id')`, pero no existe **ninguna** escritura de `session[...]` en todo el backend (verificado por grep). El login solo emite JWT (`auth.py:167-174`).
- Consecuencia: `GET /api/protected/cv` siempre responde 401, y los botones "Descargar CV" de header/about (`header.component.html:33`, `about.component.html:108`) nunca funcionan.

**P0.6 · Verificación de email vulnerable / inefectiva**
- El contador de intentos se incrementa **después** de encontrar una coincidencia (`auth.py:109-133`): un código incorrecto no cuenta, así que el límite de 5 intentos nunca se aplica y se puede adivinar sin freno.
- Códigos generados con `random.choices` (`backend/app/models/email_verification.py:28`), no con `secrets`. El alfabeto es `A-Z0-9` de 6 posiciones, pero el modal sugiere "6 dígitos" y usa placeholder `000000` (`verification-modal.component.html:14`): contrato confuso.
- Cachés de rate limit en memoria de proceso: `auth.py:15` y `__init__.py:22,80`. No son thread-safe, no se comparten entre workers de Gunicorn, crecen sin límite y no se limpian.
- No hay limpieza de `email_verifications` ni de `revoked_tokens` (existe `cleanup()` en `models/revoked_token.py:31` pero nadie la llama).

**P0.7 · Credenciales reales en un archivo no ignorado**
- `backend/env_localnuevo` es una copia exacta de `backend/.env.local` (con `DATABASE_URL`, `RESEND_API_KEY`, `SECRET_KEY`) y **no** coincide con las reglas de `.gitignore` (`backend/.env*` solo cubre nombres que empiezan por `.env`). Aparece como `??` en `git status`: un `git add -A` la publica.
- No hay `backend/.env.example` actual en el árbol (solo existió en el historial, con variables de Gmail ya obsoletas).

### P1 — Correctitud y contratos

**P1.1 · Dos fuentes de verdad para los mismos datos**
- Proyectos viven en la BD (`backend/app/seed.py`, `seed_local.py`) y también en `src/app/config/portfolio.config.ts`, con textos y tecnologías distintos (Angular 19 vs Angular 20, tres proyectos en local vs ocho en prod). El fallback de `ProjectsComponent` (`projects.component.ts:34,59` usa `PROJECTS as any`) oculta el problema en vez de resolverlo.
- El backend devuelve `technologies`/`tags` como arrays (`models/projects.py:29`, `models/blog.py:33`) y el frontend vuelve a partir strings con `as any` (`services/projects.service.ts:55-57`, `services/blog.service.ts:54-56`). El contrato no está definido en un único sitio.

**P1.2 · Bordes sin validar → 500 evitables**
- `excerpt` por defecto se corta a 297 + "..." (300 chars) pero la columna es `String(200)` (`routes/blog.py:56` vs `models/blog.py:10`): en PostgreSQL cualquier post sin excerpt puede fallar.
- `title` es `String(100)` sin validación de longitud; emails se validan con regex duplicada en tres sitios (`auth.py:29`, `contact.py:21`, `contact.service.ts:36`).
- `request.get_json()` puede devolver `None` y `data.get(...)` lanza `AttributeError`, atrapado por un `except Exception` que responde 500 con `str(e)`.
- `published=false` en `GET /api/blog/` permite leer borradores a cualquiera (`routes/blog.py:12,17-18`).

**P1.3 · Email: tres configuraciones, dos implementaciones, dos expiraciones**
- Real: Resend (`services/email_service.py`), 10 minutos.
- Muerta: Flask-Mail/Gmail (`app/utils.py:46`), 15 minutos, con `send_email_async` y `check_email_rate_limit` que no usa nadie (límites 3 vs 5 en `auth.py:17`).
- Remanente: Brevo (`config.py:59-62`) y Gmail (`config.py:30-37`) sin uso.
- El nombre del usuario se interpola sin escapar en el HTML del correo (`email_service.py:69`): inyección de HTML en email. El envío es síncrono dentro del request con `timeout=30`, contradiciendo el comentario "asíncrono".

**P1.4 · Errores como API**
- Casi todas las rutas devuelven `str(e)` al cliente (p. ej. `routes/projects.py:31`, `routes/contact.py:50`, `routes/auth.py:229`). Eso filtra detalles de BD y no deja trazabilidad útil: se registra poco y se expone mucho.

**P1.5 · Frontend con dos clientes HTTP**
- `AuthService` usa `HttpClient` directo (`services/auth.service.ts:46`) mientras el resto usa `ApiService` (`services/api.service.ts`). Se duplican base URL, credenciales y manejo de errores; `AuthService` no pasa por el `handleError` común.
- Métodos públicos muertos: `BlogService.getPost/getPostsByTag`, `ProjectsService.getProject/getFeaturedProjects/getProjectsByCategory`, `ContactService.isValidEmail/validateMessage`, `AuthService.logout/getAccessLevel/isAuthenticated` (0 usos fuera de su definición).

**P1.6 · Assets rotos**
- Se referencian 9 imágenes inexistentes: `og-image.png`, 7 de proyectos (`comai.png`, `app-message.png`, `salon-scheduler.png`, `url-shortener.png`, `worklist.png`, `san-rafael.png`, `frontend-coms.png`) y `/assets/projects/placeholder.png` del fallback. Solo existen `portfolio.png` y `san-rafael-saas.png`.

**P1.7 · SEO/routing inconsistentes**
- `app.routes.ts:15` manda cualquier URL desconocida a `AboutComponent` con 200: soft-404 para buscadores (y Vercel reescribe todo a `index.html`).
- `canonical` y `og:url` apuntan a `https://carlosjsanchez.dev/` (`index.html`, `app.component.ts:25`) mientras el despliegue documentado es `carlosjsanchezdev.vercel.app`; `og-image.png` no existe.
- `AppComponent` vuelve a añadir los mismos meta tags que ya están en `index.html` (duplicados).

**P1.8 · Accesibilidad**
- El skip-link apunta a `#main-content` (`src/index.html`) pero `<main>` no tiene ese id (`app.component.html`).
- El modal reinterpreta el código como "6 dígitos" aunque el backend genera alfanumérico.

### P2 — Arquitectura, duplicación y mantenibilidad

**P2.1 · Código muerto y roto**
- `backend/app/security.py` (67 líneas): `malicius_path` retorna un generador que siempre es *truthy* (`:22`), `check_request()` devuelve `"OK"` (`:57`) y `security_check()` intenta desempacar una tupla que nunca llega (`:61`). No se importa en ningún sitio, pero se compila y da falsa sensación de seguridad.
- `backend/app/utils.py` (191 líneas) es una segunda implementación completa de email/rate-limit, sin uso.
- `jwt_service.token_required` se importa pero nunca se usa (`routes/auth.py:8`).
- Remanentes SSR: `@angular/ssr`, `@angular/platform-server`, `express` en `package.json`; script `serve:ssr` apuntando a un `dist/my-port-folio/server` vacío; `types: ["node"]` en `tsconfig.app.json`; `dist/` y `flask_session/` obsoletos.

**P2.2 · Duplicación**
- Plantillas HTML de email completas duplicadas (~90 y ~150 líneas) con expiraciones distintas.
- Lógica de rate limit duplicada en dos módulos y con dos límites distintos.
- Datos de proyectos/owner duplicados entre seeds y config del frontend.
- CSS por componente muy voluminoso (contact 629, blog 556, about 524, projects 434 líneas) sobre un `styles.css` global de 572: candidatos claros del "Dryer".
- Regex de email repetida 3 veces.

**P2.3 · Complejidad en puntos calientes (proxy de CRAP)**
Sin cobertura, `CRAP = comp² + comp`. Funciones medidas con AST:

| Función | Complejidad | Líneas | CRAP con 0% cobertura |
|---|---:|---:|---:|
| `routes/auth.py:88 verify_code` | 13 | 105 | 182 |
| `routes/auth.py:21 request_verification` | 10 | 65 | 110 |
| `routes/auth.py:195 get_owner_info` | 9 | 36 | 90 |
| `routes/auth.py:233 get_auth_status` | 9 | 33 | 90 |
| `routes/auth.py:268 logout` | 9 | 29 | 90 |
| `services/email_service.py:11 send_verification_email` | 7 | 153 | 56 |
| `__init__.py:23 create_app` | 6 | 146 | 42 |

De 64 funciones Python, 8 superan 50 líneas. Ninguna se puede declarar bajo CRAP 10 sin tests.

**P2.4 · Otros**
- `datetime.utcnow` (deprecado en Python 3.12) en modelos y servicios; `User.query.get` legado (`auth.py:255`).
- `app/models/__init__.py` no importa `RevokedToken` (autogenerate frágil).
- `README.md:51` promete "Panel de administración de mensajes y blog" que no existe en el frontend; el stack documentado (Resend) no coincide con la config Gmail/Brevo muerta.
- No hay `render.yaml`/`Procfile` ni comando de arranque documentado para Render, aunque `gunicorn` está en `requirements.txt`.
- `run.py:47` arranca con `debug=True` si se ejecuta directamente.

### P3 — Práctica, tooling e higiene

**P3.1 · Red de seguridad ausente**
- 0 archivos `*.spec.ts`, 0 tests de Python, 0 `conftest.py`/`pytest.ini`, 0 ESLint/Prettier, 0 workflows de CI. Karma está configurado pero no hay specs.
- No existe un comando único de verificación (`make verify`/`npm run verify`). "Build the Lever" no está construida.

**P3.2 · Herramientas que exige `ub-mode`**
- En esta sesión no están disponibles `crapper`, `dryer` ni `mutator`, y sin suite de tests no tendrían insumos válidos. El plan los incorpora como herramientas instalables (`crap4py`/`radon` + `coverage`, `jscpd`, `mutmut`/Stryker) y exige primero la suite.

**P3.3 · Worktree sucio y ramas**
- Untracked: `backend/env_localnuevo` (credenciales) y `src/assets/projects/san-rafael-saas.png`.
- 4 stashes (3 de "filter-branch: rewrite", 1 "no subir estos cambios" de `backup-angular-19`), 3 ramas con divergencia (`act_bd` behind 1, `backup-angular-19` ahead 2/behind 3, `experimento-ui-nuevo` sin upstream).
- Basura local: `dist/` (2.4 MB, incluye `server/` vacío), `flask_session/` (12 K), `backend/flask_session/` (68 K), 7 `__pycache__`, `backend/logs/security.log`, `backend/instance/*.db` (3 SQLite con datos locales).
- `.gitignore` no cubre `backend/env_localnuevo`.

**P3.4 · Log / commits**
- No hay log de decisiones ni ADR; los commits mezclan fixes, limpieza y features sin evidencia de verificación.

---

## 3. Revisión explícita contra `ub-mode`

### First Make it Work

| Principio | Veredicto | Evidencia |
|---|---|---|
| Laziness Protocol (una decisión, un sitio) | 🔴 | 4 fuentes de estado de acceso; 2 fuentes de proyectos; 2 implementaciones de email |
| Foundational Thinking (forma de datos primero) | 🔴 | `read` inexistente; `excerpt` 300 vs 200; arrays vs strings en el mismo campo |
| TDD (test que falla primero) | 🔴 | 0 tests |
| Redesign from first principles | 🟠 | La migración SSR→SPA dejó restos en vez de rediseñar el corte |
| Attack the Premise | 🔴 | Premisa "el acceso se replica en capas" no atacada; ver §1 |
| Subtract Before Add | 🔴 | 258 líneas muertas siguen ahí antes de añadir features |
| Outcome-Oriented Execution | 🟠 | No hay criterio verificable por cambio (sin tests ni CI) |
| Build the Lever | 🔴 | No existe comando único de verificación |

### Architecture

| Principio | Veredicto | Evidencia |
|---|---|---|
| Model the Domain (estados ilegales imposibles) | 🔴 | `access_level` entero sin constraint; `read` sin columna; `verified`/`attempts` sin invariantes |
| Glossary | 🔴 | "verificado", "premium", "nivel 3" y "admin" se usan como sinónimos sin definición |
| Boundary Discipline (validar al entrar) | 🔴 | `get_json()` sin esquema; longitudes sin validar; regex duplicada; `str(e)` hacia fuera |
| Type System Discipline | 🟠 | `strict` activo en TS, pero `any` en servicios y `as any` en datos; DTOs desalineados |
| Idempotency | 🔴 | `create_all` al arrancar; seeds con `drop_all`; sin migración base |
| Separate Before Serializing Shared State | 🔴 | Rate limit en dict global (threads/workers); `email_request_cache` duplicado |

### Then Make it Right

| Principio | Veredicto | Evidencia |
|---|---|---|
| Fix Root Causes | 🔴 | `except Exception`/`str(e)` tapa causas; fallback estático tapa el contrato roto |
| Sequence into verifiable units | 🔴 | Commits grandes sin verificación |
| Test Behavior, Not Implementation | 🔴 | No hay tests de comportamiento (ni de otro tipo) |
| Crapper (CRAP < 10) | 🔴 | `verify_code` ≈ 182 con 0% cobertura; sin coverage no se puede cumplir |
| Dryer (duplicados ≥ 0.8) | 🔴 | Email duplicado, rate limit duplicado, datos duplicados, CSS repetido |
| Mutator (matar supervivientes) | 🔴 | Sin suite → 100% de mutantes sobreviven |
| Refactoring (pinar → cambiar → probar) | 🔴 | Sin red que pinne el comportamiento |

### Practice

| Principio | Veredicto | Evidencia |
|---|---|---|
| Keep a Log | 🔴 | No hay log de acciones/decisiones; esta auditoría lo crea en §5 |
| Guard the Context Window | 🟢 | El repo es pequeño; el problema no es contexto |
| Worktree Cleanup | 🔴 | Dist, flask_session, pycache, DBs locales, env no ignorado, ramas/stashes |
| Commit and Push | 🟠 | Se commitea, pero sin "cómo lo probé"; ramas sin integrar; untracked sensible |

---

## 4. Plan de mejora

> Orden: **contener → una sola verdad → integridad → contratos → red de seguridad → limpieza**.
> Cada unidad termina con un test que falla antes y un comando reproducible. Nada de "arreglar todo a la vez".

### Fase 0 — Contención (P0, 0.5–1 día)

> **Estado: ✅ ejecutada** (ver §7). Los tests de esta fase viven en `backend/tests/test_phase0_security.py`.

| ID | Tarea | Test / verificación de aceptación |
|---|---|---|
| 0.1 | Rotar `RESEND_API_KEY`, `SECRET_KEY`/`JWT_SECRET_KEY` y credenciales de BD. Borrar `backend/env_localnuevo` o añadirlo a `.gitignore`; verificar historial (`git log --all -- '*.env*'`). | `git status` sin `??` sensibles; `git check-ignore backend/env_localnuevo`; clave vieja invalidada en el proveedor |
| 0.2 | Proteger `projects` POST/PUT/DELETE, `blog` POST y `contact` GET/PUT con `@token_required` + `@admin_required`. Añadir `role`/`is_admin` al usuario (nivel 3 deja de ser "cualquiera que verificó"). | pytest: `401` anónimo, `403` verificado no-admin, `200` admin en los 6 endpoints |
| 0.3 | Añadir columna `read` a `ContactMessage` + migración, o eliminar el flag del endpoint. | pytest: `PUT .../read` responde 200 y persiste; segundo GET lo refleja |
| 0.4 | Unificar CV: `@token_required` + `access_level >= 3`, o eliminar la feature y sus botones. Nunca `session`. | pytest: 401 sin cookie, 200 con JWT nivel 3; `curl` real |
| 0.5 | Eliminar preflight manual; CORS por allowlist desde env, sin eco de `Origin`; decidir cookies (`SameSite=Lax` same-site, `None`+`Secure` solo cross-site). | pytest/curl: `OPTIONS` desde `https://evil.test` no devuelve `Access-Control-Allow-Origin`; login local funciona |
| 0.6 | Fail-fast de secretos: sin fallback `dev-secret-key...`; eliminar Flask-Session si no se usa (o configurarla bien); `Secure` según entorno. | App no arranca sin `SECRET_KEY`; tests de config |
| 0.7 | Dejar de devolver `str(e)`: logger con `request_id`, mensaje genérico y código de error estable. | grep sin `str(e)` en respuestas; test de payload inválido devuelve forma `{success,error,code}` |

**DoD Fase 0:** los 6 endpoints ya no son públicos, CV responde según JWT, no hay credenciales fuera de `.env` ignorado, tests nuevos en verde.

### Fase 1 — Una sola fuente de verdad para el acceso (P0/P1, 1–2 días)

> **Estado: ✅ ejecutada** (ver §8). Tests en `backend/tests/test_phase1_auth.py`.

| ID | Tarea | Test / verificación |
|---|---|---|
| 1.1 | **Rediseño first-principles:** JWT firmado en cookie `httpOnly` es la única sesión. `access_level` (1 público, 2 email verificado, 3 propietario) vive en BD con `CheckConstraint`; `role` separado. Eliminar `Flask-Session` y `sess.init_app`. | grep: no queda `session[` de auth; `CheckConstraint` probado insertando 4 → falla |
| 1.2 | Eliminar `localStorage` de verificación y la señal `isVerified` muerta (`contact.component.ts:29-32,70-118`). Tras `onVerified`, refrescar desde `GET /api/auth/status`. | test de componente: sin acceso a `localStorage`; estado viene del servicio |
| 1.3 | Endurecer `verify_code`: incrementar intentos **antes** del match, bloquear a los 5, invalidar el código al usarlo, `secrets.choice`/`secrets.token_hex`, limpiar expirados. | pytest parametrizado: 6º intento → 429; código usado no reutilizable; código expirado rechazado |
| 1.4 | Un único rate limiter (tabla BD o Redis) por email+IP, compartido entre workers; borrar los dos dicts globales. | test con dos instancias de app simulando workers comparte el límite |
| 1.5 | Cookie de logout con los mismos flags del login y `expires` real del token, no `now+720h` (`auth.py:285`). | test: cookie borrada; token revocado en blacklist |
| 1.6 | Corregir copy/UX del modal: el código es alfanumérico; placeholder y `inputmode` coherentes. | test del pipe/validación del código |

**DoD Fase 1:** `grep -R "localStorage\|session\[" backend/src` solo devuelve usos legítimos; flujo verificar → premium → CV → logout probado end-to-end.

### Fase 2 — Integridad de datos y migraciones (P1, 1–2 días)

| ID | Tarea | Test / verificación |
|---|---|---|
| 2.1 | Generar migración base desde los modelos actuales; eliminar `db.create_all()`; `flask db upgrade` sobre SQLite vacío y sobre PostgreSQL/Supabase. | CI job: contenedor vacío → `flask db upgrade` → tabla `alembic_version` + todas las tablas |
| 2.2 | Eliminar/regenerar la migración rota `7a932ed594cf`; nunca editar una migración ya aplicada en prod (crear la correctiva). | `flask db downgrade`/`upgrade` idempotente en local |
| 2.3 | Un solo comando `flask seed` idempotente (upsert por slug/título), sin `drop_all`; datos reales una sola vez. Quitar el fallback estático `PROJECTS` (o generarlo desde la BD en build). | ejecutar seed dos veces → mismo conteo; frontend sin `as any` ni datos duplicados |
| 2.4 | Contratos de entrada con esquema (Pydantic/marshmallow): longitudes, email, URLs, tags, excerpt truncado a 200; respuestas con DTOs. | tests de límites: excerpt 300 → 200; title 101 → 400; `data=None` → 400 |
| 2.5 | Paginación en blog, proyectos y mensajes; `?published=false` solo admin. | test: 50 posts → `count` y `page`; anónimo no ve borradores |
| 2.6 | Reemplazar `datetime.utcnow` por `datetime.now(timezone.utc)`, `query.get` por `db.session.get`; importar `RevokedToken` en `models/__init__.py`. | grep sin `utcnow`; `flask db migrate` no detecta cambios inesperados |
| 2.7 | Reparar o eliminar los 9 assets inexistentes; decidir cómo se versionan las imágenes de proyectos. | build + chequeo de 200 para cada `src`/`href` de imagen |

**DoD Fase 2:** BD vacía → migrate → seed → API responde; nada de tablas creadas por el factory; tests de integración con SQLite en memoria.

### Fase 3 — Contratos, borde y sustracción (P1/P2, 2–3 días)

| ID | Tarea | Test / verificación |
|---|---|---|
| 3.1 | Contrato único API: `technologies`/`tags` siempre arrays; tipos TS espejo del DTO; eliminar splits defensivos y `any`/`as any` en `services/`. | contract test (JSON schema) backend↔frontend; `tsc --noEmit` sin `any` en servicios |
| 3.2 | Todo el HTTP pasa por `ApiService` (incluido `AuthService`); un solo manejo de error/retry; `retry` solo en idempotentes. | tests de servicio con `HttpTestingController` |
| 3.3 | Un solo servicio de email: Resend, plantilla en archivo, nombre escapado, timeout corto y envío fuera del request (cola/hilo con límite); borrar `utils.py`, Flask-Mail, Brevo y sus dependencias. | grep `utils.py`/`flask_mail`/`BREVO` sin referencias; test de escape `<script>` en nombre |
| 3.4 | Quitar PII del bundle: teléfono/email solo desde `owner_info` autenticado; footer sin email o con formulario; alinear niveles de `seed_owner_info`. | inspección del bundle sin `317 691` ni `cjsatlas`; test de `owner-info` por nivel |
| 3.5 | Sustracción: borrar `security.py`, `token_required` si se reemplaza, métodos Angular muertos, ruta `footer`, SSR deps/script, `Nl2brPipe` si el contenido pasa a markdown seguro. | `grep` de símbolos = 0 usos; build sin warnings de deps |
| 3.6 | SEO/404: ruta `**` a `NotFoundComponent` (o status real en el host), un solo set de meta tags, canonical/OG alineados al dominio real, `og-image` creado. | auditoría Lighthouse/SEO; `curl` de URL inexistente |
| 3.7 | Accesibilidad: `id="main-content"` o corregir skip-link; revisar foco del modal y `aria-live` del timer. | axe/Lighthouse sin errores críticos |

**DoD Fase 3:** un solo cliente HTTP, un solo email, un solo contrato, bundle sin PII, sin código muerto.

### Fase 4 — Red de seguridad y herramientas ub-mode (P2, 2–3 días)

| ID | Tarea | Test / verificación |
|---|---|---|
| 4.1 | Backend: pytest + fixtures (`app` con SQLite en memoria, `client`, usuario admin/verificado); cobertura de auth, contact, projects, blog, protected. | `pytest --cov` ≥ 80% en rutas; falla por debajo |
| 4.2 | Frontend: TestBed + `HttpTestingController` para `AuthService`, `ApiService`, `ContactService`; componentes críticos (contact, modal, blog). | `ng test --watch=false --browsers=ChromeHeadless` en verde |
| 4.3 | `make verify` / `npm run verify` = typecheck + lint + tests + build. CI en GitHub Actions con Postgres service para migraciones. | pipeline verde en PR; branch protection |
| 4.4 | Instalar y correr **Crapper** (`coverage` + `radon`/`crap4py`), **Dryer** (`jscpd`, umbral 0.8) y **Mutator** (`mutmut` Python, Stryker TS). Registrar baseline. | reporte CRAP con `verify_code` < 10; duplicación < 5%; mutation score con umbral acordado |
| 4.5 | Refactorizar con red: `verify_code` (13), `request_verification` (10), `create_app` (146 líneas), plantillas de email, CSS duplicado. | mismos tests en verde antes/después; CRAP y duplicación medidos |

**DoD Fase 4:** CI obligatorio, `make verify` local = CI, CRAP/dryer/mutator con umbrales y evidencia en el repo.

### Fase 5 — Limpieza y cierre (P2/P3, 0.5 día)

| ID | Tarea | Verificación |
|---|---|---|
| 5.1 | Revisar stashes y ramas: integrar o borrar `experimento-ui-nuevo`, decidir `backup-angular-19`, limpiar los 3 stashes de `filter-branch`; commit del asset nuevo. | `git stash list` vacío o documentado; `git branch -vv` sin divergencias sin dueño |
| 5.2 | Borrar artefactos locales: `dist/`, `flask_session/`, `backend/flask_session/`, `__pycache__`, `backend/logs/`, `backend/instance/*.db` (confirmar que no hay datos irrecuperables). | `git status --ignored` sin ruido; tamaño del checkout reducido |
| 5.3 | `.env.example` actualizado (solo Resend, BD, secretos, URL frontend); README veraz: quitar "panel admin", corregir stack/migraciones; documentar arranque Render (`gunicorn`, `flask db upgrade`). | nuevo dev levanta front+back+BD solo con README |
| 5.4 | Añadir `docs/LOG.md` (decisiones y por qué) y plantilla de PR con "qué cambié / por qué / cómo lo probé". | primer PR usando la plantilla |
| 5.5 | Commits pequeños y ordenados por fase; push a `master` al final. | historial legible; CI verde |

---

## 5. Registro de acciones de esta auditoría

| # | Acción | Motivo |
|---|---|---|
| 1 | `git status/log/branch/stash` | Conocer estado real y trabajo no versionado |
| 2 | Lectura de todos los archivos de `backend/app`, `migrations`, seeds y `run*.py` | Verificar contratos, auth y flujo de datos |
| 3 | Lectura de todos los `.ts/.html` de `src/app`, `environments`, configs | Verificar cliente, estado y duplicaciones |
| 4 | `py_compile` del backend | Descartar errores de sintaxis (OK) |
| 5 | AST de complejidad/longitud por función | Proxy objetivo de CRAP ante ausencia de cobertura |
| 6 | Enumeración de rutas y métodos | Contar endpoints y detectar los no protegidos |
| 7 | Comparación assets referenciados vs existentes | Evitar imágenes rotas silenciosas |
| 8 | `grep` de usos de servicios/`session`/`security.py` | Confirmar código muerto y CV roto |
| 9 | Comparación `env_localnuevo` vs `.env.local` y `git check-ignore` | Confirmar riesgo de credenciales |
| 10 | Revisión de historial de `.env*`, stashes y ramas | Descartar/confirmar fuga histórica |
| 11 | Inspección del bundle `dist/` | Confirmar PII embebida (teléfono/email) |

**No ejecutado (y por qué):** binarios de `crapper/dryer/mutator` no disponibles en la sesión; `ng build`, `ng test` y `pytest` requieren instalar dependencias (`node_modules` y venv ausentes). El plan de Fase 4 los incorpora como paso previo a cualquier refactor.

---

## 6. Criterio de éxito global

1. Ningún endpoint sensible responde sin JWT y rol adecuado.
2. Una sola fuente de verdad para acceso (JWT + BD), cero `localStorage`/sesión Flask para auth.
3. `flask db upgrade` funciona en BD vacía y `seed` es idempotente.
4. `make verify` (typecheck + lint + tests + build) corre en local y en CI; cobertura backend ≥ 80% en rutas.
5. CRAP < 10 en funciones tocadas, duplicación < 5%, bundle sin PII, 0 assets rotos, worktree limpio.
6. README y `.env.example` describen lo que el código realmente hace.

---

## 7. Ejecución Fase 0

**Estado:** código y tests completados. Queda una acción externa del usuario: rotar credenciales.

### Cambios aplicados

| Archivo | Cambio |
|---|---|
| `backend/app/config.py` | Secretos sin fallback; `ADMIN_EMAILS`, `CORS_ORIGINS` y flags de cookie configurables; se elimina la config de Flask-Session |
| `backend/app/__init__.py` | Fail-fast de secretos; CORS con allowlist (sin eco de `Origin`); se elimina el preflight manual y Flask-Session; handler de excepciones genérico |
| `backend/app/api_utils.py` | Helpers `json_body()` y `error_response()` para validar el borde una sola vez |
| `backend/app/services/jwt_service.py` | Secreto desde `current_app.config`; token desde header o cookie; decoradores `token_required` y `admin_required` |
| `backend/app/routes/projects.py` | POST/PUT/DELETE exigen admin; JSON inválido → 400; errores genéricos; `db.get_or_404` |
| `backend/app/routes/blog.py` | POST exige admin; excerpt truncado a 200; errores genéricos |
| `backend/app/routes/contact.py` | GET exige admin; se retira `PUT /<id>/read` roto; POST sigue público |
| `backend/app/routes/protected.py` | CV usa JWT (header o cookie) y nivel 3; ya no depende de `session` |
| `backend/app/routes/auth.py` | Estado y logout solo con JWT; cookie con flags configurables; errores genéricos; logout revoca con el `exp` real |
| `backend/requirements.txt` | Se retiran Flask-Session, cachelib y msgspec (sin uso) |
| `.gitignore` / `backend/.env.example` | Se ignoran copias `backend/env_*`; plantilla de entorno actualizada |
| `backend/env_localnuevo` | **Eliminado**: era copia idéntica de `.env.local` (verificado por sha256) y no estaba ignorado |

### Evidencia

```
cd backend
.venv/bin/python -m pytest -q
13 passed
```

Tests (rojo → verde):
- escrituras de proyectos: 401 anónimo / 403 verificado / 201 admin;
- POST de blog: 401 / 403 / 201;
- inbox de contactos: 401 / 403 / 200 admin (header y cookie);
- endpoint `mark-read` eliminado (404);
- POST de contacto sigue público (201);
- CV: 401 sin token, 403 nivel 2, 200 nivel 3;
- CORS: no eco a `https://evil.example`, sí al origen configurado;
- JSON inválido: 400 sin detalles internos;
- secretos faltantes: `RuntimeError` (fail-fast);
- cookie de verificación: `HttpOnly`, `SameSite=Lax`, sin `Secure` en local.

Smoke test del factory con configuración tipo producción: 21 rutas cargan y CORS/ADMIN/cookie toman los valores esperados.

### Acción pendiente del usuario (no automatizable desde el repo)

1. **Rotar** `RESEND_API_KEY`, `SECRET_KEY`/`JWT_SECRET_KEY` y la contraseña de `DATABASE_URL`, porque la copia `env_localnuevo` pudo quedar expuesta fuera de git.
2. Configurar en Render: `SECRET_KEY`, `ADMIN_EMAILS`, `AUTH_COOKIE_SECURE=true`, `AUTH_COOKIE_SAMESITE=None`, `FRONTEND_URL`.
3. Revisar el remoto por si `env_localnuevo` llegó a algún push (`git log --all -- backend/env_localnuevo`).

### Deuda trasladada a fases siguientes

- Migración de esquema para `read`/`role`: no fue necesaria en Fase 0 (se eliminó el endpoint roto y el admin se resuelve por `ADMIN_EMAILS`); Fase 2 la reemplaza con un baseline real.
- Rate limiting compartido, endurecimiento de `verify_code`, eliminación de `localStorage` y PII del bundle: Fase 1.
- `session` ya no se usa para auth; Flask-Session queda instalado en el venv local hasta reinstalar, pero ya no está en `requirements.txt` ni se inicializa.

---

## 8. Ejecución Fase 1

**Estado:** código y tests listos; Fase 1 y rediseño base entregados en el commit `69434cc`.

### Decisiones de diseño

- **Tres niveles explícitos:** `1 = público`, `2 = email verificado`, `3 = propietario/admin`.
  El servidor asigna 3 solo si el email está en `ADMIN_EMAILS`; cualquier otro email
  verificado recibe 2. Antes, cualquier verificado recibía 3 y el gating era decorativo.
- **Autorización de administración:** allowlist `ADMIN_EMAILS` (sin columna nueva ni migración).
- **Una sola rate limit por verificación:** tabla `rate_limit_hits` compartida por workers
  (email 5/hora + IP 20/hora). Se eliminan los dos dicts en memoria.
- **Código de verificación:** generado con `secrets`, comparado con `secrets.compare_digest`,
  un solo código activo por email, intentos contados antes de comparar, bloqueo real a los 5,
  expiración/limpieza al emitir uno nuevo.
- **`owner_info`:** email y ubicación nivel 1; teléfono/WhatsApp/horario/CV/portafolio nivel 2.
- **Frontend:** se elimina por completo `localStorage` (`portfolio_verified`, `isVerified`,
  `storeVerification`); el estado se deriva de `GET /api/auth/status` y de la cookie JWT.
  El gating visual pasa de `>= 3` a `>= 2` y el modal habla de 6 caracteres alfanuméricos.

### Cambios aplicados

| Archivo | Cambio |
|---|---|
| `backend/app/models/user.py` | Niveles 1/2/3 con `CheckConstraint`; default 2; constantes exportadas |
| `backend/app/models/email_verification.py` | `secrets.choice`, `MAX_ATTEMPTS`, `TTL_MINUTES`, invalidación y limpieza |
| `backend/app/models/rate_limit.py` + `services/rate_limit.py` | Ventana deslizante persistida en BD |
| `backend/app/routes/auth.py` | Verificación endurecida, niveles correctos, rate limit compartido |
| `backend/app/routes/protected.py` | CV para nivel ≥ 2 |
| `backend/app/__init__.py` | Se eliminan los dicts globales y el limiter en memoria |
| `backend/seed_owner_info.py` | Niveles 1/2 coherentes con el gating |
| `src/app/services/auth.service.ts` | `checkAuthStatus()` devuelve observable y refresca el subject |
| `src/app/contact/*`, `about`, `header` | Sin `localStorage`; gating visual a nivel 2 |
| `src/app/components/verification-modal/*` | Copy/placeholder alfanumérico |

### Evidencia

```
cd backend
.venv/bin/python -m pytest
23 passed

npm run build
Application bundle generation complete. [82.209 seconds]
Initial total 461.51 kB (budget 600 kB warning / 1 MB error)
```

Tests nuevos (11): nivel 2 para visitante, nivel 3 para owner, intentos que bloquean,
código de un solo uso, código nuevo invalida el anterior, expiración, rate limit por
email, rate limiter compartido en BD, filtro de `owner_info` por nivel y formato del código.

### Pendiente antes de commitear / desplegar

1. **Re-sembrar `owner_info`** en la BD real (el script ahora inserta niveles 1/2; las filas
   viejas nivel 3 no se actualizan solas): `python seed_owner_info.py` con el entorno correcto.
2. **Rotar `SECRET_KEY`** (ya recomendado en Fase 0) invalida los JWT viejos que pudieran
   llevar `access_level=3`; sin rotación siguen vigentes hasta 30 días.
3. Probar en local el flujo: pedir código → verificar → ver teléfono/WhatsApp/CV → logout.
   El envío real de email usa Resend; para una prueba sin email se puede leer el código en
   `email_verifications` o usar el entorno de test.
4. Tests de frontend: no se ejecutaron porque no hay Chrome/Karma en esta máquina; `ng build`
   pasa y valida plantillas y tipos.

### Deuda trasladada

- Migración Alembic para `rate_limit_hits` y el `CHECK` de `access_level`; quitar `create_all` (Fase 2).
- Eliminar PII del bundle y `localStorage` residual ya no existe; queda el teléfono/email en
  `portfolio.config.ts` y footer (Fase 3).
- Tests de frontend y CI (Fase 4).

### Incidencia de arranque local (2026-12-01)

`run_local.py` fallaba porque `backend/.env.local` tenía una `DATABASE_URL` de
Supabase con un tenant inexistente (`tenant/user ... not found`). No era un bug
del código: `create_app()` intentaba `db.create_all()` contra esa BD.

Correcciones:
- `.env.local` (ignorado por git) pasa a `DATABASE_URL=sqlite:///portfolio_local.db`
  y se elimina la URL obsoleta; `ADMIN_EMAILS` queda explícito.
- `run_local.py` resuelve `.env.local` desde su propio directorio (funciona aunque
  se ejecute desde la raíz), usa `127.0.0.1` por defecto, muestra la BD real sin
  credenciales y advierte si apunta a una BD remota.
- `run.py` deja de forzar `debug=True`.
- Se ejecutó `seed_owner_info.py` contra SQLite: email/ubicación nivel 1 y
  teléfono/WhatsApp/horario/CV nivel 2.
- README actualizado con los comandos reales, requisitos, tests, solución de
  problemas y separación SQLite local vs Supabase producción.

Estado: backend verificado en `http://127.0.0.1:5001` (`/health` 200, 3 proyectos,
3 posts, owner-info público correcto).
