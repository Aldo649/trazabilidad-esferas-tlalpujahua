"""Pruebas automáticas del proyecto (biblioteca estándar unittest).

Ejecutar desde la raíz del repositorio:
    python -m unittest discover -s tests -v
"""

import sqlite3
import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

from trazabilidad.carga import cargar_datos  # noqa: E402
from trazabilidad.conexion import crear_conexion  # noqa: E402
from trazabilidad.consultas import CONSULTAS  # noqa: E402
from trazabilidad.esquema import crear_tablas  # noqa: E402
from trazabilidad.optimizacion import particion_para, particiones_a_leer  # noqa: E402
from trazabilidad.transaccion import registrar_inspeccion_con_insumo  # noqa: E402


def base_cargada() -> sqlite3.Connection:
    """Crea una base en memoria con las 12 tablas y los datos de ejemplo."""
    conn = crear_conexion(":memory:")
    crear_tablas(conn)
    cargar_datos(conn, RAIZ / "data")
    return conn


def stock(conn, id_lote_insumo: int) -> float:
    return conn.execute(
        "SELECT cantidad_disponible FROM lotes_insumo WHERE id_lote_insumo = ?", (id_lote_insumo,)
    ).fetchone()[0]


class PruebasEsquema(unittest.TestCase):
    def test_doce_tablas(self):
        conn = base_cargada()
        total = conn.execute(
            "SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        ).fetchone()[0]
        self.assertEqual(total, 12)

    def test_check_balance_rechaza_piezas_perdidas(self):
        conn = base_cargada()
        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute("""INSERT INTO inspecciones_calidad
                (id_lote, id_etapa, id_artesano, cantidad_entrada, cantidad_aprobada,
                 cantidad_merma, cantidad_retrabajo) VALUES (3, 3, 3, 50, 40, 5, 0)""")

    def test_llave_foranea_activa(self):
        conn = base_cargada()
        with self.assertRaises(sqlite3.IntegrityError):
            conn.execute("DELETE FROM modelos_esfera WHERE id_modelo = 1")


class PruebasConsultas(unittest.TestCase):
    def test_quince_consultas_ejecutan(self):
        conn = base_cargada()
        self.assertEqual(len(CONSULTAS), 15)
        for titulo, sql, parametros in CONSULTAS:
            with self.subTest(titulo=titulo):
                conn.execute(sql, parametros).fetchall()

    def test_merma_soplado(self):
        conn = base_cargada()
        filas = conn.execute(CONSULTAS[1][1]).fetchall()
        self.assertEqual(filas[0][1], "Soplado")
        self.assertAlmostEqual(filas[0][4], 7.22)


class PruebasTransaccion(unittest.TestCase):
    def test_commit_descuenta_stock(self):
        conn = base_cargada()
        r = registrar_inspeccion_con_insumo(conn, 3, 1, 1, 120, 114, 6, 0, 1, 2.50)
        self.assertTrue(r.exito)
        self.assertAlmostEqual(stock(conn, 1), 37.50)

    def test_rollback_por_stock_insuficiente(self):
        conn = base_cargada()
        r = registrar_inspeccion_con_insumo(conn, 3, 2, 2, 114, 110, 4, 0, 2, 10.00)
        self.assertFalse(r.exito)
        self.assertAlmostEqual(stock(conn, 2), 4.00)

    def test_rollback_deshace_pasos_previos(self):
        """El UNIQUE falla en el INSERT: el stock no debe cambiar (atomicidad)."""
        conn = base_cargada()
        registrar_inspeccion_con_insumo(conn, 3, 1, 1, 120, 114, 6, 0, 1, 2.50)
        r = registrar_inspeccion_con_insumo(conn, 3, 1, 1, 120, 114, 6, 0, 1, 2.50)
        self.assertFalse(r.exito)
        self.assertAlmostEqual(stock(conn, 1), 37.50)
        self.assertFalse(conn.in_transaction)

    def test_cierre_en_empaque(self):
        conn = base_cargada()
        registrar_inspeccion_con_insumo(conn, 3, 6, 5, 100, 100, 0, 0, 3, 1.00)
        estado, fin = conn.execute(
            "SELECT estado, fecha_fin FROM lotes_produccion WHERE id_lote = 3").fetchone()
        self.assertEqual(estado, "Completado")
        self.assertIsNotNone(fin)


class PruebasParticiones(unittest.TestCase):
    def test_funcion_de_particion(self):
        self.assertEqual(particion_para("2023-05-01 00:00:00"), "p2024")
        self.assertEqual(particion_para("2026-11-01 10:00:00"), "p2026")
        self.assertEqual(particion_para("2031-01-01 00:00:00"), "p_futuro")

    def test_poda(self):
        self.assertEqual(particiones_a_leer("2026-01-01", "2026-12-31"), ["p2026"])
        self.assertEqual(particiones_a_leer("2025-06-01", "2026-02-01"), ["p2025", "p2026"])


if __name__ == "__main__":
    unittest.main()
