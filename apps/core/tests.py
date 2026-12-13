"""Pruebas específicas del núcleo.

Las pruebas transversales de la estructura inicial están en
tests/test_smoke.py.
"""

from io import StringIO

from django.core.management import call_command
from django.test import SimpleTestCase


class AjustarSecuenciasTests(SimpleTestCase):
    """El ajuste de secuencias solo aplica a PostgreSQL."""

    def test_omite_en_sqlite(self):
        salida = StringIO()
        call_command("ajustar_secuencias", stdout=salida)
        self.assertIn("omitido", salida.getvalue())
