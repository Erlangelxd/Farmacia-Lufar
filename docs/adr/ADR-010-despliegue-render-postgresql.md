# ADR-010: Despliegue gratuito en Render con PostgreSQL

**Estado:** Aceptado

## Contexto

El sistema funciona de forma local con SQLite y debe publicarse para que el
equipo y los evaluadores accedan a la aplicación con los datos existentes. Se
busca un despliegue sin costo, sin reescribir la aplicación y conservando el
flujo local.

Render ofrece servicios web gratuitos, pero su filesystem es efímero: un
archivo `db.sqlite3` se pierde en cada reinicio o redeploy. Tampoco permite
discos persistentes en el plan gratuito. Su PostgreSQL gratuito tiene 1 GB y
expira a los 30 días.

## Decisión

Mantener SQLite como base de datos local y usar PostgreSQL en Render mediante
la variable `DATABASE_URL`, traducida por `dj-database-url`. La aplicación no
cambia su código entre entornos.

El despliegue se define en `render.yaml` y `build.sh`:

- Servicio web gratuito con Gunicorn y workers `gthread`.
- PostgreSQL gratuito de Render para una puesta en marcha inmediata.
- WhiteNoise para servir los estáticos desde el proceso de Django.
- `/healthz/` como health check.
- Migraciones, `sync_roles`, ajuste de secuencias y creación opcional de
  superusuario durante el build.
- Python fijado con `.python-version`.

Para conservar datos más allá de los 30 días, se documenta el uso de una
PostgreSQL gratuita externa (Neon o Supabase) en `DATABASE_URL`.

## Consecuencias

### Positivas

- El despliegue inicial es gratuito y no requiere cambiar la arquitectura.
- El desarrollo local sigue funcionando con SQLite sin configuración extra.
- PostgreSQL permite varios usuarios y conserva los datos fuera del filesystem
  efímero.
- El build es idempotente y automatiza migraciones, roles y estáticos.

### Negativas

- Hay dos motores de base de datos: SQLite en local y PostgreSQL en producción.
- La PostgreSQL gratuita de Render expira a los 30 días.
- El servicio gratuito se suspende tras unos 15 minutos sin tráfico, por lo que
  la primera visita puede tardar.
- Los archivos subidos a `media/` no persisten sin almacenamiento externo.

### Riesgos

- Pérdida de datos al expirar la base gratuita. Mitigación: migrar a una base
  externa antes del vencimiento y mantener respaldos.
- Diferencias entre SQLite y PostgreSQL. Mitigación: usar el ORM, probar el
  fixture en una base limpia y ejecutar `ajustar_secuencias` después de
  `loaddata`.
- Errores de configuración de hosts o CSRF. Mitigación: usar
  `RENDER_EXTERNAL_HOSTNAME` y documentar `DJANGO_CSRF_TRUSTED_ORIGINS`.

## Alternativas descartadas

- **SQLite en Render:** sencillo, pero los datos se pierden en cada reinicio.
- **Disco persistente en Render:** requiere un plan pago, contrario al
  requisito de gratuidad.
- **PostgreSQL externo como única opción:** conserva datos, pero exige crear
  otra cuenta antes de la primera demostración; se documenta como alternativa
  recomendada para persistencia.
- **Reescribir la aplicación para otro proveedor:** innecesario; Django y
  Gunicorn funcionan en Render sin cambios de arquitectura.
