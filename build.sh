#!/usr/bin/env bash
# Build de producción para Render.
set -o errexit
set -o pipefail
set -o nounset

echo "==> Instalando dependencias"
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

echo "==> Recolectando archivos estáticos"
python manage.py collectstatic --no-input

echo "==> Aplicando migraciones"
python manage.py migrate --no-input

echo "==> Sincronizando permisos de los roles"
python manage.py sync_roles

echo "==> Ajustando secuencias de PostgreSQL (si aplica)"
python manage.py ajustar_secuencias

echo "==> Asegurando superusuario (opcional)"
python manage.py crear_superusuario

echo "==> Build completado"
