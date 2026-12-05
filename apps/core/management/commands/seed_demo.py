"""Carga datos de demostración sin borrar ni reemplazar datos existentes."""

from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from django.utils.crypto import get_random_string

from apps.accounts.constants import ADMIN_GROUP, SELLER_GROUP
from apps.catalogo.models import (
    Categoria,
    FormaFarmaceutica,
    Laboratorio,
    Presentacion,
    Producto,
)
from apps.clientes.models import Cliente
from apps.compras.models import Compra, Proveedor
from apps.compras.services import recibir_compra, registrar_compra
from apps.inventario.models import Lote
from apps.inventario.services import crear_lote
from apps.ventas.models import DetalleVenta
from apps.ventas.services import registrar_venta

User = get_user_model()


class Command(BaseCommand):
    help = (
        "Agrega registros de demostración para catálogo, inventario, compras "
        "y ventas; conserva los datos existentes."
    )

    @transaction.atomic
    def handle(self, *args, **options):
        passwords = {}
        admin = self._get_demo_user("demo_admin", ADMIN_GROUP, passwords)
        seller = self._get_demo_user("demo_vendedor", SELLER_GROUP, passwords)

        today = timezone.localdate()
        category, _ = Categoria.objects.get_or_create(
            nombre="Demostración",
            defaults={"descripcion": "Categoría para datos de prueba."},
        )
        lab, _ = Laboratorio.objects.get_or_create(
            nombre="Laboratorio de Prueba",
            defaults={"pais": "Bolivia"},
        )
        tablet, _ = FormaFarmaceutica.objects.get_or_create(nombre="Tableta")
        capsule, _ = FormaFarmaceutica.objects.get_or_create(nombre="Cápsula")
        solution, _ = FormaFarmaceutica.objects.get_or_create(
            nombre="Solución"
        )
        box, _ = Presentacion.objects.get_or_create(nombre="Caja")
        bottle, _ = Presentacion.objects.get_or_create(nombre="Frasco")
        unit, _ = Presentacion.objects.get_or_create(nombre="Unidad")

        product_specs = (
            {
                "codigo": "DEMO-001",
                "nombre": "Paracetamol 500 mg (Demo)",
                "principio_activo": "Paracetamol",
                "forma_farmaceutica": tablet,
                "presentacion": box,
                "concentracion": "500 mg",
                "precio_venta": Decimal("4.00"),
                "stock_minimo": 10,
            },
            {
                "codigo": "DEMO-002",
                "nombre": "Ibuprofeno 400 mg (Demo)",
                "principio_activo": "Ibuprofeno",
                "forma_farmaceutica": capsule,
                "presentacion": box,
                "concentracion": "400 mg",
                "precio_venta": Decimal("6.50"),
                "stock_minimo": 8,
            },
            {
                "codigo": "DEMO-003",
                "nombre": "Vitamina C 1 g (Demo)",
                "principio_activo": "Ácido ascórbico",
                "forma_farmaceutica": tablet,
                "presentacion": box,
                "concentracion": "1 g",
                "precio_venta": Decimal("2.50"),
                "stock_minimo": 5,
            },
            {
                "codigo": "DEMO-004",
                "nombre": "Alcohol 70% (Demo)",
                "principio_activo": "Alcohol etílico",
                "forma_farmaceutica": solution,
                "presentacion": bottle,
                "concentracion": "70%",
                "precio_venta": Decimal("12.00"),
                "stock_minimo": 5,
            },
            {
                "codigo": "DEMO-005",
                "nombre": "Termómetro digital (Demo)",
                "principio_activo": "",
                "forma_farmaceutica": None,
                "presentacion": unit,
                "concentracion": "",
                "precio_venta": Decimal("30.00"),
                "stock_minimo": 2,
            },
        )
        productos = {}
        for spec in product_specs:
            code = spec["codigo"]
            defaults = {
                **spec,
                "categoria": category,
                "laboratorio": lab,
                "unidad_medida": "UNIDAD",
                "activo": True,
                "descripcion": "Producto ficticio para pruebas locales.",
            }
            defaults.pop("codigo")
            producto, _ = Producto.objects.get_or_create(
                codigo=code,
                defaults=defaults,
            )
            productos[code] = producto

        proveedor, _ = Proveedor.objects.get_or_create(
            nit="DEMO-900001",
            defaults={
                "nombre": "Distribuidora de Prueba Lufar",
                "telefono": "70000000",
                "email": "proveedor.demo@example.test",
                "direccion": "Registro ficticio para pruebas",
                "contacto": "Contacto Demo",
                "activo": True,
            },
        )
        cliente, _ = Cliente.objects.get_or_create(
            tipo_documento=Cliente.TipoDocumento.CI,
            numero_documento="DEMO-10001",
            defaults={
                "nombre": "Cliente de Prueba Uno",
                "telefono": "70000001",
                "activo": True,
                "creado_por": admin,
            },
        )
        Cliente.objects.get_or_create(
            tipo_documento=Cliente.TipoDocumento.CI,
            numero_documento="DEMO-10002",
            defaults={
                "nombre": "Cliente de Prueba Dos",
                "telefono": "70000002",
                "activo": True,
                "creado_por": admin,
            },
        )

        lotes = {}
        lot_specs = (
            ("DEMO-001", "DEMO-PARA-A", 30, "2.00", 120),
            ("DEMO-001", "DEMO-PARA-B", 20, "1.80", 360),
            ("DEMO-002", "DEMO-IBU-A", 15, "3.10", 240),
            ("DEMO-003", "DEMO-VITC-A", 8, "1.20", 500),
            ("DEMO-004", "DEMO-ALC-A", 2, "7.00", 180),
            ("DEMO-004", "DEMO-ALC-VENCIDO", 2, "6.50", -10),
        )
        for product_code, lot_code, quantity, cost, days_to_expiry in lot_specs:
            producto = productos[product_code]
            lote = Lote.objects.filter(
                producto=producto,
                codigo_lote=lot_code,
            ).first()
            if lote is None:
                lote = crear_lote(
                    producto=producto,
                    codigo_lote=lot_code,
                    fecha_fabricacion=today - timedelta(days=90),
                    fecha_vencimiento=today
                    + timedelta(days=days_to_expiry),
                    stock_inicial=Decimal(quantity),
                    costo_unitario=Decimal(cost),
                    usuario=admin,
                    motivo="Carga de demostración para pruebas locales.",
                )
            lotes[lot_code] = lote

        self._create_purchase_examples(
            proveedor=proveedor,
            admin=admin,
            producto=productos["DEMO-005"],
            producto_recibido=productos["DEMO-002"],
            lote_recibido=lotes["DEMO-IBU-A"],
        )
        self._create_sale_example(
            seller=seller,
            customer=cliente,
            product=productos["DEMO-001"],
        )

        self.stdout.write(
            self.style.SUCCESS(
                "Datos de demostración listos. No se borraron ni editaron "
                "registros existentes."
            )
        )
        for code, producto in productos.items():
            self.stdout.write(
                f"  {code}: {producto.nombre}"
            )
        self.stdout.write(
            "  Inventario: lotes FEFO, stock bajo, lote vencido y un "
            "producto sin existencias."
        )
        for username, password in passwords.items():
            self.stdout.write(
                self.style.WARNING(
                    f"Cuenta nueva {username}: contraseña {password}"
                )
            )
        if not passwords:
            self.stdout.write(
                "Las cuentas demo ya existían; no se cambiaron sus "
                "contraseñas."
            )

    def _get_demo_user(self, username, group_name, passwords):
        group, _ = Group.objects.get_or_create(name=group_name)
        user = User.objects.filter(username=username).first()
        if user:
            if not user.groups.filter(pk=group.pk).exists():
                raise CommandError(
                    f"La cuenta {username} ya existe con otra configuración; "
                    "no se modificó."
                )
            return user

        password = get_random_string(24)
        user = User.objects.create_user(
            username=username,
            password=password,
            first_name="Usuario",
            last_name="Demo",
            email=f"{username}@example.test",
        )
        user.groups.add(group)
        passwords[username] = password
        return user

    def _create_purchase_examples(
        self,
        *,
        proveedor,
        admin,
        producto,
        producto_recibido,
        lote_recibido,
    ):
        factura_borrador = "DEMO-COMPRA-BORRADOR"
        if not Compra.objects.filter(numero_factura=factura_borrador).exists():
            registrar_compra(
                proveedor=proveedor,
                usuario=admin,
                numero_factura=factura_borrador,
                observaciones="Borrador ficticio para probar edición/anulación.",
                lineas=[
                    {
                        "producto": producto,
                        "cantidad": 10,
                        "costo_unitario": Decimal("20.00"),
                    }
                ],
            )

        factura_recibida = "DEMO-COMPRA-RECIBIDA"
        if Compra.objects.filter(numero_factura=factura_recibida).exists():
            return
        compra = registrar_compra(
            proveedor=proveedor,
            usuario=admin,
            numero_factura=factura_recibida,
            observaciones="Recepción ficticia para probar ingreso a inventario.",
            lineas=[
                {
                    "producto": producto_recibido,
                    "cantidad": 5,
                    "costo_unitario": Decimal("3.10"),
                }
            ],
        )
        detalle = compra.detalles.get()
        recibir_compra(
            compra=compra,
            usuario=admin,
            lotes_por_detalle={detalle.pk: lote_recibido},
        )

    def _create_sale_example(self, *, seller, customer, product):
        if DetalleVenta.objects.filter(codigo_producto=product.codigo).exists():
            return
        total = product.precio_venta * 2
        registrar_venta(
            vendedor=seller,
            cliente=customer,
            metodo_pago="EFECTIVO",
            monto_recibido=total + Decimal("5.00"),
            lineas=[{"producto": product, "cantidad": 2}],
        )
