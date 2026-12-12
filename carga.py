"""Sección 2. Carga de datos de ejemplo desde los archivos CSV de data/."""

import csv
from pathlib import Path

from .esquema import ORDEN_CARGA


def _leer_csv(ruta: Path) -> tuple[list[str], list[list]]:
    """Lee un CSV en UTF-8. Las celdas vacías se convierten en NULL (None)."""
    with open(ruta, encoding="utf-8", newline="") as archivo:
        lector = csv.reader(archivo)
        columnas = next(lector)
        filas = [[valor if valor != "" else None for valor in fila] for fila in lector]
    return columnas, filas


def cargar_tabla(conn, tabla: str, ruta_csv: Path) -> int:
    """Inserta todas las filas de un CSV en la tabla indicada.

    Se usan parámetros (?) en lugar de concatenar texto, lo que evita
    inyección SQL y deja que SQLite aplique los CHECK y las llaves foráneas.
    """
    columnas, filas = _leer_csv(ruta_csv)
    marcadores = ", ".join("?" for _ in columnas)
    sentencia = f"INSERT INTO {tabla} ({', '.join(columnas)}) VALUES ({marcadores})"
    conn.executemany(sentencia, filas)
    return len(filas)


def cargar_datos(conn, carpeta_datos: Path) -> dict[str, int]:
    """Carga las 12 tablas en orden y en una sola transacción.

    Si cualquier fila viola una restricción, se hace ROLLBACK y la base queda
    vacía: o se cargan todos los datos o ninguno.
    """
    conteo = {}
    conn.execute("BEGIN")
    try:
        for tabla in ORDEN_CARGA:
            conteo[tabla] = cargar_tabla(conn, tabla, carpeta_datos / f"{tabla}.csv")
        conn.execute("COMMIT")
    except Exception:
        conn.execute("ROLLBACK")
        raise
    return conteo
