"""Sección 5. Optimización: índices, particionamiento y vistas.

Cada técnica imprime una prueba ANTES y DESPUÉS en la terminal.
"""

import csv
from pathlib import Path

from .reporte import ejecutar_e_imprimir, imprimir_tabla, imprimir_titulo

# ---------------------------------------------------------------------------
# 5.1 ÍNDICES
# ---------------------------------------------------------------------------
INDICES = [
    # Acelera la búsqueda de lotes por estado y fecha
    "CREATE INDEX idx_lotes_estado_fecha ON lotes_produccion (estado, fecha_inicio)",
    # Acelera los KPI de merma por etapa y fecha
    "CREATE INDEX idx_insp_etapa_fecha ON inspecciones_calidad (id_etapa, fecha_inspeccion)",
    # Acelera el rastreo de artesanos por fecha
    "CREATE INDEX idx_insp_artesano_fecha ON inspecciones_calidad (id_artesano, fecha_inspeccion)",
    # Acelera el agrupamiento de defectos por tipo y acción
    "CREATE INDEX idx_detalle_defecto_accion ON detalle_defectos (id_defecto, accion_tomada)",
]

CONSULTA_PRUEBA_INDICE = """
    SELECT ic.id_etapa, SUM(ic.cantidad_merma) AS merma
    FROM inspecciones_calidad ic
    WHERE ic.id_etapa = 1 AND ic.fecha_inspeccion >= '2026-11-01'
    GROUP BY ic.id_etapa
"""


def _mostrar_indices(conn, tabla: str) -> None:
    """Equivale a SHOW INDEX FROM tabla."""
    filas = []
    for _, nombre, unico, origen, _ in conn.execute(f"PRAGMA index_list('{tabla}')"):
        columnas = [c[2] for c in conn.execute(f"PRAGMA index_info('{nombre}')")]
        filas.append((nombre, "Sí" if unico else "No", origen, ", ".join(columnas)))
    imprimir_tabla(["indice", "unico", "origen", "columnas"], filas)


def _mostrar_plan(conn, sql: str) -> list[str]:
    """Equivale a EXPLAIN: muestra cómo SQLite resolverá la consulta.

    SCAN   = recorre toda la tabla (Full Table Scan).
    SEARCH = va directo a las filas usando un índice.
    """
    pasos = [fila[3] for fila in conn.execute("EXPLAIN QUERY PLAN " + sql)]
    imprimir_tabla(["plan_de_ejecucion"], [(p,) for p in pasos])
    return pasos


def demostrar_indices(conn) -> tuple[list[str], list[str]]:
    """Muestra índices y plan de ejecución antes y después de crearlos."""
    imprimir_titulo("5.1 ANTES: índices existentes en inspecciones_calidad (sin los nuevos)")
    _mostrar_indices(conn, "inspecciones_calidad")

    imprimir_titulo("5.1 ANTES: plan de ejecución (SCAN = recorre toda la tabla)")
    plan_antes = _mostrar_plan(conn, CONSULTA_PRUEBA_INDICE)

    conn.execute("BEGIN")
    for sentencia in INDICES:
        conn.execute(sentencia)
    conn.execute("COMMIT")

    imprimir_titulo("5.1 DESPUÉS: índices (deben aparecer idx_insp_etapa_fecha e idx_insp_artesano_fecha)")
    _mostrar_indices(conn, "inspecciones_calidad")

    imprimir_titulo("5.1 DESPUÉS: plan de ejecución (SEARCH ... USING INDEX idx_insp_etapa_fecha)")
    plan_despues = _mostrar_plan(conn, CONSULTA_PRUEBA_INDICE)
    return plan_antes, plan_despues


# ---------------------------------------------------------------------------
# 5.2 PARTICIONAMIENTO POR RANGO (AÑO)
# ---------------------------------------------------------------------------
# SQLite no tiene PARTITION BY nativo. Se implementa el mismo modelo que
# MySQL a mano: una tabla física por partición, cada una con un CHECK que
# garantiza su rango de años, una vista que las une (UNION ALL) y un
# "enrutador" que decide en qué partición va cada fila y cuáles leer.
#
# (nombre, año_inicial_incluido, año_final_excluido)  -> VALUES LESS THAN
PARTICIONES = [
    ("p2024", None, 2025),      # 2024 y anteriores
    ("p2025", 2025, 2026),      # 2025
    ("p2026", 2026, 2027),      # 2026
    ("p_futuro", 2027, None),   # MAXVALUE
]

_ANIO = "CAST(strftime('%Y', fecha_inspeccion) AS INTEGER)"


def _tabla_particion(nombre: str) -> str:
    return f"historico_inspecciones_{nombre}"


def crear_tabla_particionada(conn) -> None:
    """Crea las 4 particiones físicas y la vista que las presenta como una tabla."""
    conn.execute("BEGIN")
    for nombre, desde, hasta in PARTICIONES:
        condiciones = []
        if desde is not None:
            condiciones.append(f"{_ANIO} >= {desde}")
        if hasta is not None:
            condiciones.append(f"{_ANIO} < {hasta}")
        conn.execute(f"""
            CREATE TABLE {_tabla_particion(nombre)} (
                id_registro      INTEGER NOT NULL,
                codigo_lote      TEXT    NOT NULL,
                nombre_etapa     TEXT    NOT NULL,
                fecha_inspeccion TEXT    NOT NULL,
                cantidad_entrada INTEGER NOT NULL CHECK (cantidad_entrada >= 0),
                cantidad_merma   INTEGER NOT NULL CHECK (cantidad_merma >= 0),
                PRIMARY KEY (id_registro, fecha_inspeccion),
                CONSTRAINT chk_rango_{nombre} CHECK ({' AND '.join(condiciones)})
            )""")
    union = "\nUNION ALL\n".join(
        f"SELECT '{n}' AS particion, * FROM {_tabla_particion(n)}" for n, _, _ in PARTICIONES
    )
    conn.execute(f"CREATE VIEW historico_inspecciones AS {union}")
    conn.execute("COMMIT")


def particion_para(fecha: str) -> str:
    """Función de partición: devuelve el nombre de la partición de una fecha."""
    anio = int(fecha[:4])
    for nombre, desde, hasta in PARTICIONES:
        if (desde is None or anio >= desde) and (hasta is None or anio < hasta):
            return nombre
    raise ValueError(f"Fecha fuera de rango: {fecha}")


def insertar_historico(conn, filas: list[tuple]) -> None:
    """Inserta filas (codigo_lote, etapa, fecha, entrada, merma) en su partición."""
    siguiente_id = conn.execute(
        "SELECT COALESCE(MAX(id_registro), 0) + 1 FROM historico_inspecciones"
    ).fetchone()[0]
    conn.execute("BEGIN")
    for codigo, etapa, fecha, entrada, merma in filas:
        conn.execute(
            f"INSERT INTO {_tabla_particion(particion_para(fecha))} VALUES (?, ?, ?, ?, ?, ?)",
            (siguiente_id, codigo, etapa, fecha, int(entrada), int(merma)),
        )
        siguiente_id += 1
    conn.execute("COMMIT")


def particiones_a_leer(desde: str, hasta: str) -> list[str]:
    """Poda de particiones: solo las que se cruzan con el rango [desde, hasta]."""
    anio_ini, anio_fin = int(desde[:4]), int(hasta[:4])
    return [
        nombre for nombre, d, h in PARTICIONES
        if (h is None or anio_ini < h) and (d is None or anio_fin >= d)
    ]


def consultar_historico(conn, desde: str, hasta: str) -> tuple[list[str], list[tuple]]:
    """Consulta el histórico leyendo únicamente las particiones necesarias."""
    leidas = particiones_a_leer(desde, hasta)
    sql = " UNION ALL ".join(
        f"SELECT * FROM {_tabla_particion(n)} WHERE fecha_inspeccion BETWEEN ? AND ?"
        for n in leidas
    )
    filas = conn.execute(sql, (desde, hasta) * len(leidas)).fetchall()
    return leidas, filas


def _conteo_particiones(conn) -> list[tuple]:
    return [
        (n, conn.execute(f"SELECT COUNT(*) FROM {_tabla_particion(n)}").fetchone()[0])
        for n, _, _ in PARTICIONES
    ]


def demostrar_particionamiento(conn, carpeta_datos: Path) -> list[tuple]:
    """Crea la tabla particionada, la llena y muestra el conteo antes/después."""
    crear_tabla_particionada(conn)

    imprimir_titulo("5.2 ANTES: filas por partición (tabla vacía, todo en 0)")
    imprimir_tabla(["particion", "filas"], _conteo_particiones(conn))

    # Copia las inspecciones actuales al histórico...
    actuales = conn.execute("""
        SELECT lp.codigo_lote, ep.nombre_etapa, ic.fecha_inspeccion,
               ic.cantidad_entrada, ic.cantidad_merma
        FROM inspecciones_calidad ic
        INNER JOIN lotes_produccion lp  ON ic.id_lote = lp.id_lote
        INNER JOIN etapas_produccion ep ON ic.id_etapa = ep.id_etapa
        ORDER BY ic.id_inspeccion
    """).fetchall()
    insertar_historico(conn, actuales)

    # ...y agrega los registros históricos de años anteriores (CSV).
    with open(carpeta_datos / "historico_inspecciones_previo.csv", encoding="utf-8", newline="") as f:
        lector = csv.reader(f)
        next(lector)
        insertar_historico(conn, [tuple(fila) for fila in lector])

    conteo = _conteo_particiones(conn)
    imprimir_titulo("5.2 DESPUÉS: filas por partición (1, 1, 8, 0)")
    imprimir_tabla(["particion", "filas"], conteo)

    leidas, filas = consultar_historico(conn, "2026-01-01 00:00:00", "2026-12-31 23:59:59")
    imprimir_titulo("5.2 Poda de particiones: una consulta de 2026 solo debe leer p2026")
    imprimir_tabla(["particiones_leidas", "filas_devueltas"], [(", ".join(leidas), len(filas))])
    return conteo


# ---------------------------------------------------------------------------
# 5.3 VISTAS
# ---------------------------------------------------------------------------
VISTAS = {
    "vw_kpi_merma_etapa": """
        CREATE VIEW vw_kpi_merma_etapa AS
        SELECT ep.orden_etapa, ep.nombre_etapa,
               COALESCE(SUM(ic.cantidad_entrada), 0) AS total_entrada,
               COALESCE(SUM(ic.cantidad_merma), 0)   AS total_merma,
               ROUND(100.0 * COALESCE(SUM(ic.cantidad_merma), 0)
                     / NULLIF(SUM(ic.cantidad_entrada), 0), 2) AS pct_merma
        FROM etapas_produccion ep
        LEFT JOIN inspecciones_calidad ic ON ep.id_etapa = ic.id_etapa
        GROUP BY ep.id_etapa, ep.orden_etapa, ep.nombre_etapa""",
    "vw_trazabilidad_entregas": """
        CREATE VIEW vw_trazabilidad_entregas AS
        SELECT el.id_envio, c.nombre_comercial AS cliente, el.fecha_envio,
               lp.codigo_lote, me.nombre AS modelo, el.cajas_enviadas, el.reclamo_registrado
        FROM envios_lote el
        INNER JOIN clientes c          ON el.id_cliente = c.id_cliente
        INNER JOIN lotes_produccion lp ON el.id_lote = lp.id_lote
        INNER JOIN modelos_esfera me   ON lp.id_modelo = me.id_modelo""",
}


def demostrar_vistas(conn) -> None:
    """Crea las vistas y las consulta con una sola línea cada una."""
    for nombre, sentencia in VISTAS.items():
        conn.execute(f"DROP VIEW IF EXISTS {nombre}")  # equivale a CREATE OR REPLACE
        conn.execute(sentencia)
    ejecutar_e_imprimir(conn, "5.3 VISTA 1: vw_kpi_merma_etapa",
                        "SELECT * FROM vw_kpi_merma_etapa ORDER BY orden_etapa")
    ejecutar_e_imprimir(conn, "5.3 VISTA 2: vw_trazabilidad_entregas",
                        "SELECT * FROM vw_trazabilidad_entregas ORDER BY id_envio")
