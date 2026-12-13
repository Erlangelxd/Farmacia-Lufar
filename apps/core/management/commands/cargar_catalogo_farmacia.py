"""Carga un catálogo inicial de farmacia sin reemplazar productos existentes."""

from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.catalogo.models import (
    Categoria,
    FormaFarmaceutica,
    Presentacion,
    Producto,
)


# Código, nombre, principio activo, forma, presentación, concentración,
# categoría, unidad, precio inicial en Bs y stock mínimo.
PRODUCTOS = (
    ("Paracetamol 650 mg tabletas", "Paracetamol", "Tableta", "Caja", "650 mg", "Analgésicos y fiebre", "CAJA", "10.00", 8),
    ("Paracetamol 1 g tabletas", "Paracetamol", "Tableta", "Caja", "1 g", "Analgésicos y fiebre", "CAJA", "12.00", 8),
    ("Ibuprofeno 200 mg tabletas", "Ibuprofeno", "Tableta", "Caja", "200 mg", "Analgésicos y fiebre", "CAJA", "9.00", 8),
    ("Ibuprofeno 600 mg tabletas", "Ibuprofeno", "Tableta", "Caja", "600 mg", "Analgésicos y fiebre", "CAJA", "16.00", 5),
    ("Naproxeno 250 mg tabletas", "Naproxeno", "Tableta", "Caja", "250 mg", "Analgésicos y fiebre", "CAJA", "14.00", 5),
    ("Diclofenaco 50 mg tabletas", "Diclofenaco", "Tableta", "Caja", "50 mg", "Analgésicos y fiebre", "CAJA", "12.00", 5),
    ("Ácido acetilsalicílico 100 mg tabletas", "Ácido acetilsalicílico", "Tableta", "Caja", "100 mg", "Analgésicos y fiebre", "CAJA", "8.00", 5),
    ("Metamizol 500 mg tabletas", "Metamizol", "Tableta", "Caja", "500 mg", "Analgésicos y fiebre", "CAJA", "15.00", 5),
    ("Paracetamol gotas 100 mg/ml", "Paracetamol", "Gotas", "Frasco", "100 mg/ml", "Analgésicos y fiebre", "FRASCO", "18.00", 5),
    ("Paracetamol suspensión oral 120 mg/5 ml", "Paracetamol", "Suspensión", "Frasco", "120 mg/5 ml", "Analgésicos y fiebre", "FRASCO", "20.00", 5),
    ("Omeprazol 20 mg cápsulas", "Omeprazol", "Cápsula", "Caja", "20 mg", "Gastrointestinal", "CAJA", "15.00", 8),
    ("Lansoprazol 30 mg cápsulas", "Lansoprazol", "Cápsula", "Caja", "30 mg", "Gastrointestinal", "CAJA", "22.00", 5),
    ("Carbonato de calcio tabletas masticables", "Carbonato de calcio", "Tableta masticable", "Caja", "500 mg", "Gastrointestinal", "CAJA", "15.00", 5),
    ("Simeticona gotas", "Simeticona", "Gotas", "Frasco", "40 mg/ml", "Gastrointestinal", "FRASCO", "18.00", 5),
    ("Sales de rehidratación oral", "Sales de rehidratación oral", "Polvo", "Sobre", "27.9 g", "Gastrointestinal", "SOBRE", "5.00", 12),
    ("Loperamida 2 mg cápsulas", "Loperamida", "Cápsula", "Caja", "2 mg", "Gastrointestinal", "CAJA", "12.00", 5),
    ("Lactulosa solución oral", "Lactulosa", "Solución", "Frasco", "667 mg/ml", "Gastrointestinal", "FRASCO", "35.00", 3),
    ("Bismuto suspensión oral", "Subsalicilato de bismuto", "Suspensión", "Frasco", "262 mg/15 ml", "Gastrointestinal", "FRASCO", "32.00", 3),
    ("Loratadina 10 mg tabletas", "Loratadina", "Tableta", "Caja", "10 mg", "Alergias y respiratorio", "CAJA", "10.00", 8),
    ("Cetirizina 10 mg tabletas", "Cetirizina", "Tableta", "Caja", "10 mg", "Alergias y respiratorio", "CAJA", "12.00", 8),
    ("Clorfenamina 4 mg tabletas", "Clorfenamina", "Tableta", "Caja", "4 mg", "Alergias y respiratorio", "CAJA", "8.00", 5),
    ("Dextrometorfano jarabe", "Dextrometorfano", "Jarabe", "Frasco", "15 mg/5 ml", "Alergias y respiratorio", "FRASCO", "25.00", 5),
    ("Ambroxol jarabe", "Ambroxol", "Jarabe", "Frasco", "15 mg/5 ml", "Alergias y respiratorio", "FRASCO", "22.00", 5),
    ("Solución salina nasal", "Cloruro de sodio", "Solución", "Frasco", "0.9%", "Alergias y respiratorio", "FRASCO", "18.00", 5),
    ("Pastillas para la garganta", "Antisépticos bucofaríngeos", "Pastilla", "Caja", "Según envase", "Alergias y respiratorio", "CAJA", "18.00", 5),
    ("Bálsamo mentolado tópico", "Mentol y alcanfor", "Ungüento", "Frasco", "Según envase", "Alergias y respiratorio", "FRASCO", "22.00", 4),
    ("Ácido ascórbico 500 mg tabletas", "Ácido ascórbico", "Tableta", "Frasco", "500 mg", "Vitaminas y suplementos", "FRASCO", "25.00", 5),
    ("Vitamina E 400 UI cápsulas", "Vitamina E", "Cápsula", "Caja", "400 UI", "Vitaminas y suplementos", "CAJA", "38.00", 4),
    ("Complejo B tabletas", "Vitaminas del complejo B", "Tableta", "Caja", "Según envase", "Vitaminas y suplementos", "CAJA", "18.00", 5),
    ("Multivitamínico adultos", "Multivitamínico", "Tableta", "Frasco", "Según envase", "Vitaminas y suplementos", "FRASCO", "38.00", 4),
    ("Vitamina D3 1000 UI", "Colecalciferol", "Cápsula", "Frasco", "1000 UI", "Vitaminas y suplementos", "FRASCO", "35.00", 4),
    ("Zinc 20 mg tabletas", "Zinc", "Tableta", "Caja", "20 mg", "Vitaminas y suplementos", "CAJA", "18.00", 5),
    ("Hierro 200 mg tabletas", "Sulfato ferroso", "Tableta", "Caja", "200 mg", "Vitaminas y suplementos", "CAJA", "15.00", 5),
    ("Ácido fólico 5 mg tabletas", "Ácido fólico", "Tableta", "Caja", "5 mg", "Vitaminas y suplementos", "CAJA", "12.00", 5),
    ("Clotrimazol crema 1%", "Clotrimazol", "Crema", "Tubo", "1%", "Cuidado de la piel", "TUBO", "18.00", 5),
    ("Hidrocortisona crema 1%", "Hidrocortisona", "Crema", "Tubo", "1%", "Cuidado de la piel", "TUBO", "20.00", 4),
    ("Diclofenaco gel tópico", "Diclofenaco", "Gel", "Tubo", "1%", "Cuidado de la piel", "TUBO", "25.00", 4),
    ("Vaselina sólida", "Petrolato", "Ungüento", "Frasco", "Según envase", "Cuidado de la piel", "FRASCO", "15.00", 4),
    ("Crema humectante", "Emolientes", "Crema", "Tubo", "Según envase", "Cuidado de la piel", "TUBO", "28.00", 4),
    ("Óxido de zinc crema", "Óxido de zinc", "Crema", "Tubo", "20%", "Cuidado de la piel", "TUBO", "18.00", 4),
    ("Alcohol medicinal 70% 250 ml", "Alcohol etílico", "Solución", "Frasco", "70%", "Higiene y cuidado personal", "FRASCO", "12.00", 8),
    ("Agua oxigenada 10 volúmenes", "Peróxido de hidrógeno", "Solución", "Frasco", "3%", "Higiene y cuidado personal", "FRASCO", "10.00", 5),
    ("Antiséptico de yodo", "Povidona yodada", "Solución", "Frasco", "10%", "Higiene y cuidado personal", "FRASCO", "28.00", 4),
    ("Gel antibacterial 250 ml", "Alcohol etílico", "Gel", "Frasco", "70%", "Higiene y cuidado personal", "FRASCO", "22.00", 6),
    ("Jabón neutro", "Jabón", "Barra", "Unidad", "Según envase", "Higiene y cuidado personal", "UNIDAD", "8.00", 6),
    ("Pasta dental familiar", "Fluoruro de sodio", "Pasta", "Tubo", "Según envase", "Higiene y cuidado personal", "TUBO", "20.00", 6),
    ("Cepillo dental adulto", "", "", "Unidad", "", "Higiene y cuidado personal", "UNIDAD", "12.00", 6),
    ("Champú infantil", "Champú", "Solución", "Frasco", "Según envase", "Higiene y cuidado personal", "FRASCO", "28.00", 4),
    ("Toallas higiénicas paquete", "", "", "Paquete", "", "Higiene y cuidado personal", "PAQUETE", "18.00", 6),
    ("Pañales infantiles paquete", "", "", "Paquete", "Talla surtida", "Higiene y cuidado personal", "PAQUETE", "55.00", 4),
    ("Algodón hidrófilo 100 g", "Algodón", "", "Paquete", "100 g", "Primeros auxilios", "PAQUETE", "12.00", 5),
    ("Gasa estéril paquete", "Gasa", "", "Paquete", "10 unidades", "Primeros auxilios", "PAQUETE", "15.00", 5),
    ("Venda elástica 10 cm", "Venda elástica", "", "Unidad", "10 cm", "Primeros auxilios", "UNIDAD", "18.00", 4),
    ("Esparadrapo hipoalergénico", "Cinta médica", "", "Rollo", "2.5 cm", "Primeros auxilios", "ROLLO", "12.00", 4),
    ("Curitas adhesivas surtidas", "Apósito adhesivo", "", "Caja", "20 unidades", "Primeros auxilios", "CAJA", "12.00", 6),
    ("Guantes de examen desechables", "Guantes de nitrilo", "", "Caja", "100 unidades", "Primeros auxilios", "CAJA", "65.00", 4),
    ("Mascarilla quirúrgica", "Mascarilla", "", "Paquete", "10 unidades", "Primeros auxilios", "PAQUETE", "18.00", 6),
    ("Jeringa desechable 5 ml", "Jeringa", "", "Unidad", "5 ml", "Primeros auxilios", "UNIDAD", "2.50", 10),
    ("Glucómetro digital", "", "", "Unidad", "Con estuche", "Dispositivos y accesorios", "UNIDAD", "150.00", 2),
    ("Tensiómetro digital", "", "", "Unidad", "Adulto", "Dispositivos y accesorios", "UNIDAD", "280.00", 2),
    ("Oxímetro de pulso", "", "", "Unidad", "Adulto", "Dispositivos y accesorios", "UNIDAD", "180.00", 2),
    ("Tiras reactivas para glucómetro", "", "", "Caja", "50 unidades", "Dispositivos y accesorios", "CAJA", "110.00", 3),
    ("Bolsa de agua caliente", "", "", "Unidad", "2 litros", "Dispositivos y accesorios", "UNIDAD", "55.00", 2),
    ("Nebulizador compacto", "", "", "Unidad", "Adulto e infantil", "Dispositivos y accesorios", "UNIDAD", "320.00", 2),
)


class Command(BaseCommand):
    help = "Añade 64 productos de catálogo para una farmacia en funcionamiento."

    @transaction.atomic
    def handle(self, *args, **options):
        categorias = {
            nombre: Categoria.objects.get_or_create(
                nombre=nombre,
                defaults={"descripcion": f"Productos de {nombre.lower()}."},
            )[0]
            for nombre in {item[5] for item in PRODUCTOS}
        }
        formas = {
            nombre: FormaFarmaceutica.objects.get_or_create(nombre=nombre)[0]
            for nombre in {item[2] for item in PRODUCTOS if item[2]}
        }
        presentaciones = {
            nombre: Presentacion.objects.get_or_create(nombre=nombre)[0]
            for nombre in {item[3] for item in PRODUCTOS}
        }

        # Convierte los cinco artículos ficticios previamente cargados en
        # referencias normales, manteniendo sus relaciones con ventas y lotes.
        referencias = (
            ("DEMO-001", "FAR-0001", "Paracetamol 500 mg tabletas", "Paracetamol", "500 mg", Decimal("8.00"), 10, "Analgésicos y fiebre", "Tableta", "Caja"),
            ("DEMO-002", "FAR-0002", "Ibuprofeno 400 mg tabletas", "Ibuprofeno", "400 mg", Decimal("12.00"), 8, "Analgésicos y fiebre", "Tableta", "Caja"),
            ("DEMO-003", "FAR-0003", "Vitamina C 1 g efervescente", "Ácido ascórbico", "1 g", Decimal("28.00"), 5, "Vitaminas y suplementos", "Tableta efervescente", "Tubo"),
            ("DEMO-004", "FAR-0004", "Alcohol medicinal 70% 500 ml", "Alcohol etílico", "70%", Decimal("18.00"), 5, "Higiene y cuidado personal", "Solución", "Frasco"),
            ("DEMO-005", "FAR-0005", "Termómetro digital clínico", "", "", Decimal("45.00"), 2, "Dispositivos y accesorios", "", "Unidad"),
        )
        for old_code, code, name, ingredient, concentration, price, minimum, category_name, form_name, presentation_name in referencias:
            producto = Producto.objects.filter(codigo=old_code).first()
            if producto:
                producto.codigo = code
                producto.nombre = name
                producto.principio_activo = ingredient
                producto.concentracion = concentration
                producto.precio_venta = price
                producto.stock_minimo = minimum
                producto.categoria = categorias[category_name]
                producto.laboratorio = None
                producto.forma_farmaceutica = formas.get(form_name)
                producto.presentacion = presentaciones[presentation_name]
                producto.unidad_medida = "UNIDAD"
                producto.descripcion = "Producto de catálogo farmacéutico."
                producto.save()

        categoria_antigua = Categoria.objects.filter(
            nombre__iexact="Demostración"
        ).first()
        if categoria_antigua and not categoria_antigua.productos.exists():
            categoria_antigua.nombre = "Otros productos"
            categoria_antigua.descripcion = "Productos de uso general."
            categoria_antigua.save()

        creados = 0
        for indice, item in enumerate(PRODUCTOS, start=101):
            nombre, ingrediente, forma, presentacion, concentracion, categoria, unidad, precio, minimo = item
            _, creado = Producto.objects.get_or_create(
                codigo=f"FAR-{indice:04d}",
                defaults={
                    "nombre": nombre,
                    "principio_activo": ingrediente,
                    "forma_farmaceutica": formas.get(forma),
                    "presentacion": presentaciones[presentacion],
                    "concentracion": concentracion,
                    "categoria": categorias[categoria],
                    "unidad_medida": unidad,
                    "precio_venta": Decimal(precio),
                    "stock_minimo": minimo,
                    "descripcion": "Producto de catálogo farmacéutico.",
                    "activo": True,
                },
            )
            creados += int(creado)

        total = Producto.objects.count()
        self.stdout.write(
            self.style.SUCCESS(
                f"Catálogo actualizado: {creados} productos nuevos; "
                f"{total} productos en total."
            )
        )
