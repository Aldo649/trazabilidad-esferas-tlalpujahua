"""Punto de entrada del proyecto.

Ejecuta, en orden, las 6 secciones del trabajo final:
  1. Creación de las 12 tablas
  2. Carga de datos de ejemplo (CSV)
  3. Consultas DML (15 consultas)
  4. Transacción con control de errores
  5. Optimización: índices, particionamiento y vistas (ANTES/DESPUÉS)
  6. Pruebas ANTES/DESPUÉS de la transacción

Uso:
    python main.py                 # base en salida/trazabilidad_tlalpujahua.db
    python main.py --memoria       # base temporal en memoria
"""

import argparse
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ / "src"))

from trazabilidad.carga import cargar_datos  # noqa: E402
from trazabilidad.conexion import crear_conexion  # noqa: E402
from trazabilidad.consultas import CONSULTAS  # noqa: E402
from trazabilidad.esquema import crear_tablas  # noqa: E402
from trazabilidad.optimizacion import (  # noqa: E402
    demostrar_indices, demostrar_particionamiento, demostrar_vistas,
)
from trazabilidad.pruebas_transaccion import ejecutar_pruebas  # noqa: E402
from trazabilidad.reporte import ejecutar_e_imprimir, imprimir_tabla, imprimir_titulo  # noqa: E402

CARPETA_DATOS = RAIZ / "data"
CARPETA_SALIDA = RAIZ / "salida"


class Duplicador:
    """Escribe lo que se imprime en la terminal y, a la vez, en un archivo."""

    def __init__(self, *destinos):
        self.destinos = destinos

    def write(self, texto):
        for destino in self.destinos:
            destino.write(texto)

    def flush(self):
        for destino in self.destinos:
            destino.flush()


def leer_argumentos():
    parser = argparse.ArgumentParser(description="Sistema de trazabilidad de esferas (Tlalpujahua)")
    parser.add_argument("--bd", default=str(CARPETA_SALIDA / "trazabilidad_tlalpujahua.db"),
                        help="ruta del archivo de base de datos SQLite")
    parser.add_argument("--memoria", action="store_true",
                        help="usar una base de datos temporal en memoria")
    parser.add_argument("--sin-reporte", action="store_true",
                        help="no guardar salida/resultados.txt")
    return parser.parse_args()


def ejecutar(ruta_bd) -> list[dict]:
    """Corre las 6 secciones y devuelve el resumen de las pruebas."""
    conn = crear_conexion(ruta_bd)

    # 1. Diseño físico
    crear_tablas(conn)
    imprimir_titulo("1. TABLAS CREADAS")
    tablas = conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' "
        "AND name NOT LIKE 'sqlite_%' ORDER BY name"
    ).fetchall()
    imprimir_tabla(["tabla"], tablas)

    # 2. Carga de datos
    conteo = cargar_datos(conn, CARPETA_DATOS)
    imprimir_titulo("2. DATOS CARGADOS DESDE data/*.csv")
    imprimir_tabla(["tabla", "filas"], list(conteo.items()))

    # 3. Consultas DML
    for titulo, sql, parametros in CONSULTAS:
        ejecutar_e_imprimir(conn, titulo, sql, parametros)

    # 5. Optimización (se corre antes de las pruebas, igual que en el script SQL)
    demostrar_indices(conn)
    demostrar_particionamiento(conn, CARPETA_DATOS)
    demostrar_vistas(conn)

    # 4 y 6. Transacción y sus pruebas ANTES/DESPUÉS
    resumen = ejecutar_pruebas(conn)
    conn.close()
    return resumen


def main() -> int:
    args = leer_argumentos()
    ruta_bd = ":memory:" if args.memoria else args.bd

    # Fuerza UTF-8 para que los acentos se vean bien también en Windows.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    if args.sin_reporte:
        resumen = ejecutar(ruta_bd)
    else:
        CARPETA_SALIDA.mkdir(exist_ok=True)
        terminal = sys.stdout
        with open(CARPETA_SALIDA / "resultados.txt", "w", encoding="utf-8") as archivo:
            sys.stdout = Duplicador(terminal, archivo)
            try:
                resumen = ejecutar(ruta_bd)
            finally:
                sys.stdout = terminal
        print(f"\nResultados guardados en: {CARPETA_SALIDA / 'resultados.txt'}")

    # Código de salida 0 si todas las pruebas se comportaron como se esperaba.
    todo_bien = all(r["esperado"] == r["obtenido"] for r in resumen)
    return 0 if todo_bien else 1


if __name__ == "__main__":
    sys.exit(main())
