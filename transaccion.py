"""Sección 4. Transacción con control de errores.

En MySQL esta lógica vivía en el procedimiento almacenado
sp_registrar_inspeccion_con_insumo. SQLite no tiene procedimientos
almacenados, así que se implementa como una función de Python que controla
la transacción de forma explícita:

    BEGIN IMMEDIATE  ->  equivale a START TRANSACTION + SELECT ... FOR UPDATE
    COMMIT           ->  confirma todos los cambios
    ROLLBACK         ->  deshace todos los cambios (equivale al EXIT HANDLER)
"""

import sqlite3
from dataclasses import dataclass

ETAPA_EMPAQUE = 6  # Etapa final: al inspeccionarla, el lote se cierra.

MENSAJE_EXITO = "ÉXITO: Inspección e insumo registrados correctamente (COMMIT)."
MENSAJE_STOCK = "ERROR: Stock insuficiente en el lote de insumo seleccionado."
MENSAJE_ERROR_SQL = ("ERROR: Transacción revertida (ROLLBACK) por violación de "
                     "integridad o error SQL.")


@dataclass
class ResultadoTransaccion:
    """Resultado de la transacción: equivale al parámetro OUT p_mensaje."""
    exito: bool
    mensaje: str
    detalle: str = ""  # Texto técnico del error de SQLite (si lo hubo)


def registrar_inspeccion_con_insumo(
    conn: sqlite3.Connection,
    id_lote: int,
    id_etapa: int,
    id_artesano: int,
    entrada: int,
    aprobada: int,
    merma: int,
    retrabajo: int,
    id_lote_insumo: int,
    cantidad_insumo: float,
) -> ResultadoTransaccion:
    """Registra una inspección y descuenta el insumo como UNA unidad de trabajo.

    O se guardan todos los cambios (COMMIT) o no se guarda ninguno (ROLLBACK).
    """
    try:
        # BEGIN IMMEDIATE toma el candado de escritura desde el inicio. Ninguna
        # otra conexión puede descontar inventario mientras esta transacción
        # está abierta (bloqueo pesimista, como FOR UPDATE en MySQL).
        conn.execute("BEGIN IMMEDIATE")

        # Paso 1. Leer el stock disponible del lote de insumo.
        fila = conn.execute(
            "SELECT cantidad_disponible FROM lotes_insumo WHERE id_lote_insumo = ?",
            (id_lote_insumo,),
        ).fetchone()
        stock_actual = fila[0] if fila else None

        # Regla de negocio: si el lote no existe o no alcanza, se cancela.
        if stock_actual is None or stock_actual < cantidad_insumo:
            conn.execute("ROLLBACK")
            return ResultadoTransaccion(False, MENSAJE_STOCK)

        # Paso 2. Registrar la inspección de calidad. Aquí actúan los CHECK
        # (balance de piezas) y el UNIQUE (un lote, una vez por etapa).
        conn.execute(
            """INSERT INTO inspecciones_calidad
                   (id_lote, id_etapa, id_artesano, cantidad_entrada,
                    cantidad_aprobada, cantidad_merma, cantidad_retrabajo)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (id_lote, id_etapa, id_artesano, entrada, aprobada, merma, retrabajo),
        )

        # Paso 3. Registrar el consumo y descontarlo del inventario.
        conn.execute(
            "INSERT INTO lote_insumo_uso (id_lote, id_lote_insumo, cantidad_usada) VALUES (?, ?, ?)",
            (id_lote, id_lote_insumo, cantidad_insumo),
        )
        conn.execute(
            """UPDATE lotes_insumo
               SET cantidad_disponible = cantidad_disponible - ?
               WHERE id_lote_insumo = ?""",
            (cantidad_insumo, id_lote_insumo),
        )

        # Paso 4. Si es la etapa final (Empaque), se cierra el lote.
        if id_etapa == ETAPA_EMPAQUE:
            conn.execute(
                """UPDATE lotes_produccion
                   SET estado = 'Completado', fecha_fin = datetime('now', 'localtime')
                   WHERE id_lote = ?""",
                (id_lote,),
            )

        conn.execute("COMMIT")
        return ResultadoTransaccion(True, MENSAJE_EXITO)

    except sqlite3.Error as error:
        # Equivale al DECLARE EXIT HANDLER FOR SQLEXCEPTION: cualquier error
        # (CHECK, FK, UNIQUE...) deshace todo lo hecho dentro de la transacción.
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        return ResultadoTransaccion(False, MENSAJE_ERROR_SQL, str(error))
