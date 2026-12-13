"""Ajusta las secuencias de PostgreSQL después de cargar un fixture.

`loaddata` inserta filas con claves primarias explícitas. En PostgreSQL eso no
avanza las secuencias, así que el siguiente registro creado desde la aplicación
intentaría reutilizar un ID existente y fallaría. Este comando deja cada
secuencia en el máximo ID actual de su tabla.

Es idempotente y no hace nada en SQLite ni en otros motores sin secuencias.
"""

from django.apps import apps
from django.core.management.base import BaseCommand
from django.core.management.color import no_style
from django.db import connection


class Command(BaseCommand):
    help = (
        "Sincroniza las secuencias de PostgreSQL con el máximo ID de cada "
        "tabla. Úsalo después de `loaddata` con un fixture de datos."
    )

    def handle(self, *args, **options):
        if connection.vendor != "postgresql":
            self.stdout.write(
                "Ajuste de secuencias omitido: la base no es PostgreSQL."
            )
            return

        models = [
            model
            for model in apps.get_models()
            if not model._meta.proxy and not model._meta.auto_created
        ]
        statements = connection.ops.sequence_reset_sql(no_style(), models)

        with connection.cursor() as cursor:
            for statement in statements:
                cursor.execute(statement)

        self.stdout.write(
            self.style.SUCCESS(
                f"Secuencias ajustadas: {len(statements)} sentencias."
            )
        )
