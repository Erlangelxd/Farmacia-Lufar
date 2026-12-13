"""Crea o promueve un superusuario desde variables de entorno.

Render no ofrece shell en los servicios gratuitos, así que esta es la vía
recomendada para crear la cuenta administradora durante el build:

    DJANGO_SUPERUSER_USERNAME=admin
    DJANGO_SUPERUSER_EMAIL=admin@example.com
    DJANGO_SUPERUSER_PASSWORD=una-clave-segura

Si las variables no están definidas, el comando no hace nada. Si el usuario
ya existe, solo completa los permisos de administrador; no cambia su
contraseña para no sobrescribir cambios hechos desde la aplicación.
"""

import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = (
        "Crea un superusuario a partir de DJANGO_SUPERUSER_USERNAME, "
        "DJANGO_SUPERUSER_EMAIL y DJANGO_SUPERUSER_PASSWORD."
    )

    def handle(self, *args, **options):
        username = os.environ.get("DJANGO_SUPERUSER_USERNAME", "").strip()
        email = os.environ.get("DJANGO_SUPERUSER_EMAIL", "").strip()
        password = os.environ.get("DJANGO_SUPERUSER_PASSWORD", "")

        if not username or not password:
            self.stdout.write(
                "Superusuario omitido: define DJANGO_SUPERUSER_USERNAME y "
                "DJANGO_SUPERUSER_PASSWORD para crearlo."
            )
            return

        User = get_user_model()
        user = User.objects.filter(username=username).first()

        if user is None:
            User.objects.create_superuser(
                username=username,
                email=email,
                password=password,
            )
            self.stdout.write(
                self.style.SUCCESS(
                    f"Superusuario {username} creado correctamente."
                )
            )
            return

        cambios = []
        if not user.is_staff:
            user.is_staff = True
            cambios.append("is_staff")
        if not user.is_superuser:
            user.is_superuser = True
            cambios.append("is_superuser")
        if email and user.email != email:
            user.email = email
            cambios.append("email")

        if cambios:
            user.save(update_fields=cambios)
            self.stdout.write(
                self.style.SUCCESS(
                    f"Usuario {username} actualizado: {', '.join(cambios)}."
                )
            )
        else:
            self.stdout.write(
                f"El superusuario {username} ya existe; no se modificó."
            )
