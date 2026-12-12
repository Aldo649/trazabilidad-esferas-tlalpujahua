"""Sección 1. Diseño físico: creación de las 12 tablas.

Equivalencias usadas al traducir de MySQL a SQLite:
  * INT AUTO_INCREMENT PRIMARY KEY -> INTEGER PRIMARY KEY AUTOINCREMENT
  * ENUM('a','b')                  -> TEXT + CHECK (columna IN ('a','b'))
  * BOOLEAN                        -> INTEGER + CHECK (columna IN (0, 1))
  * SMALLINT UNSIGNED              -> INTEGER + CHECK (columna >= 0)
  * DECIMAL(p,s)                   -> REAL (redondeo explícito con ROUND)
  * ENGINE=InnoDB                  -> no aplica: SQLite siempre es transaccional
"""

TABLAS = {
    # ---- Tabla 1: catálogo de modelos de esfera ----
    "modelos_esfera": """
        CREATE TABLE modelos_esfera (
            id_modelo       INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo_modelo   TEXT    NOT NULL UNIQUE CHECK (length(codigo_modelo) <= 15),
            nombre          TEXT    NOT NULL CHECK (length(nombre) <= 80),
            diametro_cm     REAL    NOT NULL,
            acabado         TEXT    NOT NULL
                CHECK (acabado IN ('Brillante', 'Mate', 'Escarchado', 'Decorado a mano')),
            precio_unitario REAL    NOT NULL,
            CONSTRAINT chk_diametro CHECK (diametro_cm > 0 AND diametro_cm <= 30),
            CONSTRAINT chk_precio   CHECK (precio_unitario > 0)
        )""",

    # ---- Tabla 2: catálogo de artesanos ----
    "artesanos": """
        CREATE TABLE artesanos (
            id_artesano     INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo_artesano TEXT    NOT NULL UNIQUE CHECK (length(codigo_artesano) <= 10),
            nombre          TEXT    NOT NULL,
            apellido        TEXT    NOT NULL,
            especialidad    TEXT    NOT NULL
                CHECK (especialidad IN ('Soplado', 'Plateado', 'Pintado', 'Decorado',
                                        'Corte/Empaque', 'Supervisor')),
            fecha_ingreso   TEXT    NOT NULL,
            activo          INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1))
        )""",

    # ---- Tabla 3: etapas de producción ----
    "etapas_produccion": """
        CREATE TABLE etapas_produccion (
            id_etapa            INTEGER PRIMARY KEY AUTOINCREMENT,
            orden_etapa         INTEGER NOT NULL UNIQUE,
            nombre_etapa        TEXT    NOT NULL UNIQUE,
            descripcion_control TEXT    NOT NULL,
            CONSTRAINT chk_orden_etapa CHECK (orden_etapa BETWEEN 1 AND 6)
        )""",

    # ---- Tabla 4: catálogo de tipos de defecto ----
    "tipos_defecto": """
        CREATE TABLE tipos_defecto (
            id_defecto      INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre_defecto  TEXT    NOT NULL UNIQUE,
            severidad       TEXT    NOT NULL CHECK (severidad IN ('Menor', 'Mayor', 'Crítico')),
            id_etapa_origen INTEGER NOT NULL,
            CONSTRAINT fk_defecto_etapa FOREIGN KEY (id_etapa_origen)
                REFERENCES etapas_produccion(id_etapa)
                ON DELETE RESTRICT ON UPDATE CASCADE
        )""",

    # ---- Tabla 5: catálogo de insumos ----
    "insumos": """
        CREATE TABLE insumos (
            id_insumo     INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre_insumo TEXT    NOT NULL UNIQUE,
            unidad_medida TEXT    NOT NULL
                CHECK (unidad_medida IN ('Pieza', 'Litro', 'Kilogramo', 'Caja')),
            stock_minimo  REAL    NOT NULL DEFAULT 10.00,
            CONSTRAINT chk_stock_min CHECK (stock_minimo >= 0)
        )""",

    # ---- Tabla 6: lotes de insumos recibidos de proveedores ----
    "lotes_insumo": """
        CREATE TABLE lotes_insumo (
            id_lote_insumo        INTEGER PRIMARY KEY AUTOINCREMENT,
            id_insumo             INTEGER NOT NULL,
            codigo_proveedor_lote TEXT    NOT NULL UNIQUE,
            proveedor             TEXT    NOT NULL,
            fecha_recepcion       TEXT    NOT NULL,
            cantidad_disponible   REAL    NOT NULL,
            CONSTRAINT chk_cant_disp CHECK (cantidad_disponible >= 0),
            CONSTRAINT fk_lote_insumo_cat FOREIGN KEY (id_insumo)
                REFERENCES insumos(id_insumo)
                ON DELETE RESTRICT ON UPDATE CASCADE
        )""",

    # ---- Tabla 7: lotes de producción (la "tarjeta viajera") ----
    "lotes_produccion": """
        CREATE TABLE lotes_produccion (
            id_lote          INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo_lote      TEXT    NOT NULL UNIQUE,
            id_modelo        INTEGER NOT NULL,
            fecha_inicio     TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
            fecha_fin        TEXT    NULL,
            cantidad_inicial INTEGER NOT NULL,
            estado           TEXT    NOT NULL DEFAULT 'En Proceso'
                CHECK (estado IN ('En Proceso', 'Completado', 'Detenido', 'Cancelado')),
            CONSTRAINT chk_cant_inicial CHECK (cantidad_inicial > 0),
            CONSTRAINT chk_fechas_lote  CHECK (fecha_fin IS NULL OR fecha_fin >= fecha_inicio),
            CONSTRAINT fk_lote_modelo FOREIGN KEY (id_modelo)
                REFERENCES modelos_esfera(id_modelo)
                ON DELETE RESTRICT ON UPDATE CASCADE
        )""",

    # ---- Tabla 8: consumo de insumos por lote (muchos a muchos) ----
    "lote_insumo_uso": """
        CREATE TABLE lote_insumo_uso (
            id_uso         INTEGER PRIMARY KEY AUTOINCREMENT,
            id_lote        INTEGER NOT NULL,
            id_lote_insumo INTEGER NOT NULL,
            cantidad_usada REAL    NOT NULL,
            fecha_uso      TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
            CONSTRAINT chk_cant_usada CHECK (cantidad_usada > 0),
            CONSTRAINT fk_uso_lote FOREIGN KEY (id_lote)
                REFERENCES lotes_produccion(id_lote)
                ON DELETE RESTRICT ON UPDATE CASCADE,
            CONSTRAINT fk_uso_insumo FOREIGN KEY (id_lote_insumo)
                REFERENCES lotes_insumo(id_lote_insumo)
                ON DELETE RESTRICT ON UPDATE CASCADE
        )""",

    # ---- Tabla 9: inspecciones de calidad por etapa ----
    "inspecciones_calidad": """
        CREATE TABLE inspecciones_calidad (
            id_inspeccion      INTEGER PRIMARY KEY AUTOINCREMENT,
            id_lote            INTEGER NOT NULL,
            id_etapa           INTEGER NOT NULL,
            id_artesano        INTEGER NOT NULL,
            fecha_inspeccion   TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
            cantidad_entrada   INTEGER NOT NULL CHECK (cantidad_entrada >= 0),
            cantidad_aprobada  INTEGER NOT NULL CHECK (cantidad_aprobada >= 0),
            cantidad_merma     INTEGER NOT NULL DEFAULT 0 CHECK (cantidad_merma >= 0),
            cantidad_retrabajo INTEGER NOT NULL DEFAULT 0 CHECK (cantidad_retrabajo >= 0),
            observaciones      TEXT    NULL,
            CONSTRAINT uq_lote_etapa UNIQUE (id_lote, id_etapa),
            CONSTRAINT chk_balance_piezas CHECK (
                cantidad_entrada = cantidad_aprobada + cantidad_merma + cantidad_retrabajo
            ),
            CONSTRAINT fk_insp_lote FOREIGN KEY (id_lote)
                REFERENCES lotes_produccion(id_lote) ON DELETE RESTRICT ON UPDATE CASCADE,
            CONSTRAINT fk_insp_etapa FOREIGN KEY (id_etapa)
                REFERENCES etapas_produccion(id_etapa) ON DELETE RESTRICT ON UPDATE CASCADE,
            CONSTRAINT fk_insp_artesano FOREIGN KEY (id_artesano)
                REFERENCES artesanos(id_artesano) ON DELETE RESTRICT ON UPDATE CASCADE
        )""",

    # ---- Tabla 10: desglose de defectos por inspección ----
    "detalle_defectos": """
        CREATE TABLE detalle_defectos (
            id_detalle        INTEGER PRIMARY KEY AUTOINCREMENT,
            id_inspeccion     INTEGER NOT NULL,
            id_defecto        INTEGER NOT NULL,
            cantidad_afectada INTEGER NOT NULL,
            accion_tomada     TEXT    NOT NULL
                CHECK (accion_tomada IN ('Descarte (Merma)', 'Retrabajo', 'Segunda Calidad')),
            CONSTRAINT chk_cant_afectada CHECK (cantidad_afectada > 0),
            CONSTRAINT fk_det_insp FOREIGN KEY (id_inspeccion)
                REFERENCES inspecciones_calidad(id_inspeccion)
                ON DELETE CASCADE ON UPDATE CASCADE,
            CONSTRAINT fk_det_defecto FOREIGN KEY (id_defecto)
                REFERENCES tipos_defecto(id_defecto)
                ON DELETE RESTRICT ON UPDATE CASCADE
        )""",

    # ---- Tabla 11: clientes ----
    "clientes": """
        CREATE TABLE clientes (
            id_cliente       INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre_comercial TEXT NOT NULL,
            ciudad           TEXT NOT NULL,
            telefono         TEXT NOT NULL
        )""",

    # ---- Tabla 12: envíos de lotes a clientes ----
    "envios_lote": """
        CREATE TABLE envios_lote (
            id_envio           INTEGER PRIMARY KEY AUTOINCREMENT,
            id_lote            INTEGER NOT NULL,
            id_cliente         INTEGER NOT NULL,
            fecha_envio        TEXT    NOT NULL,
            cajas_enviadas     INTEGER NOT NULL,
            reclamo_registrado INTEGER NOT NULL DEFAULT 0 CHECK (reclamo_registrado IN (0, 1)),
            CONSTRAINT chk_cajas CHECK (cajas_enviadas > 0),
            CONSTRAINT fk_envio_lote FOREIGN KEY (id_lote)
                REFERENCES lotes_produccion(id_lote) ON DELETE RESTRICT ON UPDATE CASCADE,
            CONSTRAINT fk_envio_cliente FOREIGN KEY (id_cliente)
                REFERENCES clientes(id_cliente) ON DELETE RESTRICT ON UPDATE CASCADE
        )""",
}

# Orden de carga: primero los catálogos y luego las tablas que dependen de
# ellos, para no violar ninguna llave foránea.
ORDEN_CARGA = [
    "etapas_produccion", "modelos_esfera", "artesanos", "tipos_defecto",
    "insumos", "lotes_insumo", "lotes_produccion", "lote_insumo_uso",
    "inspecciones_calidad", "detalle_defectos", "clientes", "envios_lote",
]


def crear_tablas(conn) -> None:
    """Crea las 12 tablas dentro de una sola transacción."""
    conn.execute("BEGIN")
    for sentencia in TABLAS.values():
        conn.execute(sentencia)
    conn.execute("COMMIT")
