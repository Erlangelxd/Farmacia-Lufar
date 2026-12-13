# Despliegue gratuito en Render — Farmacia Lufar

Esta guía explica cómo publicar el sistema en Render con el plan gratuito,
manteniendo SQLite para el desarrollo local y usando PostgreSQL en la nube.
También cubre cómo cargar los datos existentes y qué límites tiene el plan
gratuito.

> **Resumen:** el repositorio ya incluye `render.yaml`, `build.sh`,
> `.python-version` y las dependencias de producción. Con el blueprint, Render
> crea el servicio web y la base de datos automáticamente. La base PostgreSQL
> gratuita de Render **expira a los 30 días**; para conservar datos por más
> tiempo usa una base gratuita externa (Neon, Supabase) o un plan pago.

## 1. Cómo funciona el despliegue

| Pieza | Archivo | Función |
|---|---|---|
| Blueprint | `render.yaml` | Define el servicio web y la base PostgreSQL gratuitos. |
| Build | `build.sh` | Instala dependencias, recolecta estáticos, migra, ajusta secuencias, sincroniza roles y crea el superusuario. |
| Servidor | `gunicorn` | Ejecuta Django en producción con workers `gthread`. |
| Estáticos | WhiteNoise | Sirve CSS, JS e imágenes desde el proceso de Django. |
| Base de datos | `DATABASE_URL` | `dj-database-url` traduce la cadena a la configuración de Django. |
| Salud | `/healthz/` | Render comprueba el proceso y la base de datos. |
| Python | `.python-version` | Fija `3.14.10`, la versión por defecto actual de Render. |

El código de la aplicación no cambia entre local y producción:

- Sin `DATABASE_URL`, Django usa `db.sqlite3` (desarrollo local).
- Con `DATABASE_URL`, Django usa PostgreSQL (Render o proveedor externo).
- Sin `DJANGO_DEBUG`, el modo producción se activa solo cuando existe la
  variable `RENDER`; en local sigue siendo `DEBUG=True`.

## 2. Requisitos previos

1. Cuenta gratuita en [Render](https://dashboard.render.com/register).
2. El proyecto subido a GitHub (rama `main`).
3. El repositorio **no** debe incluir `db.sqlite3` ni `.env`; ya están en
   `.gitignore`.

Verifica antes de subir:

```bash
git status
git branch --show-current
```

## 3. Opción A — Desplegar con el blueprint (recomendada)

1. En el panel de Render, elige **New → Blueprint**.
2. Conecta el repositorio `Farmacia-Lufar` y selecciona la rama `main`.
3. Render detecta `render.yaml` y muestra el servicio `farmacia-lufar` y la
   base `farmacia-lufar-db`.
4. Cuando pida el valor de `DJANGO_SUPERUSER_PASSWORD`, escribe una contraseña
   segura. Ese valor no se guarda en el repositorio.
5. Pulsa **Apply**. Render instala dependencias, ejecuta `build.sh` y arranca
   Gunicorn.
6. Cuando el estado sea **Live**, abre la URL
   `https://farmacia-lufar.onrender.com` (el nombre puede variar).
7. Comprueba la salud en `https://TU-SERVICIO.onrender.com/healthz/`; debe
   responder `{"status": "ok"}`.

Inicia sesión con el usuario y la contraseña definidos en las variables
`DJANGO_SUPERUSER_*`.

## 4. Opción B — Crear los servicios manualmente

Si prefieres no usar el blueprint:

1. **New → PostgreSQL**, plan **Free**, región cercana.
2. **New → Web Service**, conecta el repositorio y configura:
   - Runtime: Python 3
   - Build Command: `./build.sh`
   - Start Command:
     ```bash
     gunicorn config.wsgi:application --bind 0.0.0.0:$PORT --workers 2 --threads 4 --worker-class gthread --timeout 120
     ```
   - Health Check Path: `/healthz/`
3. En **Environment**, agrega las variables de la sección 5. Para
   `DATABASE_URL`, usa la **Internal Database URL** de la base creada.
4. Despliega y espera a que el health check pase.

## 5. Variables de entorno

| Variable | Obligatoria | Valor recomendado |
|---|---|---|
| `DJANGO_DEBUG` | Sí | `False` |
| `DJANGO_SECRET_KEY` | Sí | Valor generado por Render (`generateValue: true`). |
| `DJANGO_ALLOWED_HOSTS` | Sí | `.onrender.com,localhost,127.0.0.1,[::1]` |
| `DATABASE_URL` | Sí | Cadena de conexión de PostgreSQL. |
| `DJANGO_SUPERUSER_USERNAME` | Opcional | `admin` o el usuario deseado. |
| `DJANGO_SUPERUSER_EMAIL` | Opcional | Correo del administrador. |
| `DJANGO_SUPERUSER_PASSWORD` | Opcional | Contraseña segura; no se versiona. |
| `DJANGO_TIME_ZONE` | No | `America/La_Paz` (valor por defecto). |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | No | Solo para dominios propios, separados por coma. |
| `DJANGO_SECURE_SSL_REDIRECT` | No | `False` por defecto; Render ya sirve HTTPS. |

Notas:

- `RENDER_EXTERNAL_HOSTNAME` lo inyecta Render y se añade solo a
  `ALLOWED_HOSTS` y `CSRF_TRUSTED_ORIGINS`.
- Si usas un dominio propio, agrégalo a `DJANGO_ALLOWED_HOSTS` y a
  `DJANGO_CSRF_TRUSTED_ORIGINS` con el esquema, por ejemplo
  `https://farmacia.example.com`.
- Nunca subas `.env` ni cadenas de conexión al repositorio.

## 6. Superusuario y roles

`build.sh` ejecuta `python manage.py crear_superusuario`. El comando:

- No hace nada si faltan `DJANGO_SUPERUSER_USERNAME` o
  `DJANGO_SUPERUSER_PASSWORD`.
- Crea el usuario si no existe.
- Si ya existe, solo completa `is_staff`, `is_superuser` y el correo; **no
  cambia la contraseña** para no sobrescribir cambios hechos en la aplicación.

Para cambiar una contraseña después del despliegue puedes:

1. Entrar con otro superusuario y editarla desde la gestión de usuarios, o
2. Ejecutar el comando contra la base externa desde tu equipo (sección 7).

Los grupos `Administrador` y `Vendedor` los crea la migración
`accounts.0001_create_default_groups`; `build.sh` ejecuta `sync_roles` para
asignar sus permisos.

## 7. Migrar los datos existentes

El filesystem de Render es efímero: **no subas `db.sqlite3` esperando que
persista**. Los datos deben vivir en PostgreSQL. El flujo recomendado es
exportar un fixture desde tu base local y cargarlo en la base remota.

### 7.1 Exportar el fixture (local)

```bash
cd Farmacia-Lufar
python manage.py dumpdata \
  --natural-foreign --natural-primary \
  --exclude contenttypes --exclude auth.permission \
  --exclude sessions --exclude admin.logentry \
  --indent 2 > datos_farmacia.json
```

El fixture incluye usuarios, grupos, catálogo, inventario, compras, clientes y
ventas. No incluye sesiones ni permisos de Django, que se regeneran al migrar.

> Verifica el fixture en una base limpia antes de usarlo en producción:
>
> ```bash
> python manage.py migrate
> python manage.py loaddata datos_farmacia.json
> ```

### 7.2 Cargar en Render

1. En Render, abre la base `farmacia-lufar-db` y copia la
   **External Database URL**.
2. En tu equipo, con el entorno virtual activo y las dependencias instaladas:

   ```bash
   export DATABASE_URL="postgres://USUARIO:CLAVE@HOST:5432/BASE"
   python manage.py migrate --no-input
   python manage.py loaddata datos_farmacia.json
   python manage.py ajustar_secuencias
   python manage.py sync_roles
   ```

   `ajustar_secuencias` es imprescindible en PostgreSQL: `loaddata` inserta IDs
   explícitos y, sin este paso, el primer producto o venta nuevos intentarían
   reutilizar una clave existente. El comando es idempotente y no hace nada en
   SQLite.

3. Comprueba en la aplicación que aparecen productos, ventas y usuarios.
4. Cierra la terminal o elimina la variable para no dejar la cadena de conexión
   en el historial:

   ```bash
   unset DATABASE_URL
   ```

> La carga directa desde tu equipo requiere que la base acepte conexiones
> externas. La **External Database URL** de Render sirve para esto; no uses la
> Internal URL desde fuera de Render.

### 7.3 Alternativa: respaldar y restaurar PostgreSQL

Si ya tienes datos en otra PostgreSQL:

```bash
pg_dump "$DATABASE_URL_ORIGEN" --no-owner --no-acl -Fc -f respaldo.dump
pg_restore --clean --if-exists --no-owner --no-acl \
  -d "$DATABASE_URL_DESTINO" respaldo.dump
```

No uses `db.sqlite3` como respaldo de producción una vez que la aplicación
escribe en PostgreSQL.

## 8. Límites del plan gratuito

| Recurso | Límite gratuito | Impacto |
|---|---|---|
| Servicio web | Se suspende tras ~15 min sin tráfico | La primera visita puede tardar en despertar. |
| Horas | 750 horas/mes por workspace | Suficiente para un solo servicio. |
| Filesystem | Efímero, sin discos | Los archivos subidos se pierden al reiniciar. |
| PostgreSQL | 1 GB, expira a los 30 días, sin backups | Los datos se pierden al expirar. |
| Ancho de banda | 5 GB/mes en el plan Hobby | Suficiente para uso académico. |

Recomendaciones:

- Para una **demostración o entrega**, la base gratuita de Render es
  suficiente; programa la migración antes de los 30 días.
- Para **conservar datos**, usa una PostgreSQL gratuita externa:
  [Neon](https://neon.tech/) o [Supabase](https://supabase.com/). Copia su
  cadena de conexión en `DATABASE_URL` y elimina la base de Render del
  blueprint o del panel.
- Si más adelante necesitas archivos persistentes (por ejemplo, imágenes de
  productos), usa almacenamiento externo (S3 compatible) o un plan con disco.

## 9. Actualizaciones y redeploys

- Cada push a `main` dispara un redeploy automático (`autoDeployTrigger:
  commit`).
- `build.sh` vuelve a ejecutar migraciones y `sync_roles`; es idempotente.
- Los estáticos se regeneran con `collectstatic`; WhiteNoise los sirve con
  compresión y nombres versionados.
- Si una migración falla, el deploy se detiene y Render conserva la versión
  anterior. Revisa los logs del build.

## 10. Verificación local del modo producción

Antes de subir cambios, reproduce el entorno de Render en tu equipo:

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt

DJANGO_DEBUG=False \
DJANGO_SECRET_KEY="una-clave-larga-y-segura" \
DJANGO_ALLOWED_HOSTS="localhost,127.0.0.1" \
python manage.py check --deploy

DJANGO_DEBUG=False \
DJANGO_SECRET_KEY="una-clave-larga-y-segura" \
python manage.py collectstatic --no-input

DJANGO_DEBUG=False \
DJANGO_SECRET_KEY="una-clave-larga-y-segura" \
DJANGO_ALLOWED_HOSTS="localhost,127.0.0.1" \
gunicorn config.wsgi:application --bind 127.0.0.1:8000 --workers 1
```

Abre `http://127.0.0.1:8000/healthz/` y comprueba que responde
`{"status": "ok"}`.

`check --deploy` puede mostrar `security.W004` y `security.W008`. Son
intencionales: Render termina el HTTPS y el health check interno no debe
redirigirse. Si quieres forzar HTTPS y HSTS, define
`DJANGO_SECURE_SSL_REDIRECT=True` y `DJANGO_SECURE_HSTS_SECONDS=31536000`
solo después de confirmar que el dominio funciona.

## 11. Solución de problemas

| Síntoma | Causa probable | Solución |
|---|---|---|
| El build falla en `collectstatic` | Falta una dependencia o un estático | Revisa los logs; ejecuta `collectstatic` en local. |
| `DisallowedHost` | El dominio no está en `ALLOWED_HOSTS` | Agrega el dominio o confía en `RENDER_EXTERNAL_HOSTNAME`. |
| `CSRF verification failed` | Dominio propio sin origen confiable | Agrega `https://tu-dominio` a `DJANGO_CSRF_TRUSTED_ORIGINS`. |
| `502` o el servicio no arranca | Gunicorn no escucha en `$PORT` | Revisa el Start Command y los logs. |
| La base no conecta | `DATABASE_URL` ausente o incorrecta | Usa la Internal URL dentro de Render. |
| Los datos desaparecen | Se reinició el servicio con SQLite | Usa PostgreSQL; el filesystem es efímero. |
| El admin no puede entrar | No se definió la contraseña del superusuario | Define `DJANGO_SUPERUSER_PASSWORD` o carga un fixture. |
| La primera visita tarda | El servicio gratuito estaba suspendido | Espera a que despierte; es normal. |

## 12. Volver al desarrollo local

El despliegue no altera el flujo local:

```bash
unset DATABASE_URL
python manage.py migrate
python manage.py runserver
```

Sin `DATABASE_URL`, Django vuelve a `db.sqlite3`. Mantén tus datos locales en
un archivo aparte y no los subas al repositorio.
