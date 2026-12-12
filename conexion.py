"""Creación y configuración de la conexión a la base de datos SQLite."""

import sqlite3
from pathlib import Path

# Versión mínima de SQLite: 3.25 introdujo las funciones de ventana
# (DENSE_RANK, SUM ... OVER) que usan las consultas 5 y 10.
VERSION_MINIMA_SQLITE = (3, 25, 0)


def verificar_version_sqlite() -> None:
    """Detiene el programa si la versión de SQLite es demasiado antigua."""
    if sqlite3.sqlite_version_info < VERSION_MINIMA_SQLITE:
        minima = ".".join(map(str, VERSION_MINIMA_SQLITE))
        raise RuntimeError(
            f"Se requiere SQLite {minima} o superior; "
            f"la instalada es {sqlite3.sqlite_version}. Actualice Python."
        )


def crear_conexion(ruta_bd: str | Path = ":memory:", reiniciar: bool = True) -> sqlite3.Connection:
    """Abre la base de datos y activa las opciones necesarias.

    Parámetros
    ----------
    ruta_bd : ruta del archivo .db o ":memory:" para trabajar en memoria.
    reiniciar : si es True y el archivo existe, se borra para partir de cero
                (garantiza que cada ejecución sea reproducible).
    """
    verificar_version_sqlite()
    if ruta_bd != ":memory:":
        ruta_bd = Path(ruta_bd)
        ruta_bd.parent.mkdir(parents=True, exist_ok=True)
        if reiniciar and ruta_bd.exists():
            ruta_bd.unlink()

    # isolation_level=None: modo autocommit. Así el programa controla
    # explícitamente BEGIN / COMMIT / ROLLBACK, igual que en MySQL.
    conn = sqlite3.connect(ruta_bd, isolation_level=None)

    # SQLite trae las llaves foráneas desactivadas por defecto; se activan
    # para que ON DELETE RESTRICT / ON UPDATE CASCADE funcionen como en InnoDB.
    conn.execute("PRAGMA foreign_keys = ON")
    return conn
