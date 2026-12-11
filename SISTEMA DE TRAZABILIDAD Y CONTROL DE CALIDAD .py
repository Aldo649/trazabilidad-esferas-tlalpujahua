import os
import sqlite3
import pandas as pd

DB_PATH = os.path.join("data", "esferas_tlalpujahua.db")


def conectar_bd(ruta_db: str) -> sqlite3.Connection:
    """Crea el directorio de datos, conecta a SQLite y activa llaves foráneas."""
    os.makedirs(os.path.dirname(ruta_db), exist_ok=True)
    if os.path.exists(ruta_db):
        os.remove(ruta_db)  # Reinicia la BD para ejecución reproducible
    conn = sqlite3.connect(ruta_db)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def crear_esquema(conn: sqlite3.Connection) -> None:
    """1. Diseño físico: creación de las 12 tablas con restricciones de integridad."""
    ddl = """
    CREATE TABLE modelos_esfera (
        id_modelo INTEGER PRIMARY KEY AUTOINCREMENT,
        codigo_modelo TEXT NOT NULL UNIQUE,
        nombre TEXT NOT NULL,
        diametro_cm REAL NOT NULL CHECK (diametro_cm > 0 AND diametro_cm <= 30),
        acabado TEXT NOT NULL CHECK (acabado IN ('Brillante', 'Mate', 'Escarchado', 'Decorado a mano')),
        precio_unitario REAL NOT NULL CHECK (precio_unitario > 0)
    );

    CREATE TABLE artesanos (
        id_artesano INTEGER PRIMARY KEY AUTOINCREMENT,
        codigo_artesano TEXT NOT NULL UNIQUE,
        nombre TEXT NOT NULL,
        apellido TEXT NOT NULL,
        especialidad TEXT NOT NULL CHECK (especialidad IN ('Soplado', 'Plateado', 'Pintado', 'Decorado', 'Corte/Empaque', 'Supervisor')),
        fecha_ingreso TEXT NOT NULL,
        activo INTEGER NOT NULL DEFAULT 1 CHECK (activo IN (0, 1))
    );

    CREATE TABLE etapas_produccion (
        id_etapa INTEGER PRIMARY KEY AUTOINCREMENT,
        orden_etapa INTEGER NOT NULL UNIQUE CHECK (orden_etapa BETWEEN 1 AND 6),
        nombre_etapa TEXT NOT NULL UNIQUE,
        descripcion_control TEXT NOT NULL
    );

    CREATE TABLE tipos_defecto (
        id_defecto INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre_defecto TEXT NOT NULL UNIQUE,
        severidad TEXT NOT NULL CHECK (severidad IN ('Menor', 'Mayor', 'Crítico')),
        id_etapa_origen INTEGER NOT NULL,
        FOREIGN KEY (id_etapa_origen) REFERENCES etapas_produccion(id_etapa)
            ON DELETE RESTRICT ON UPDATE CASCADE
    );

    CREATE TABLE insumos (
        id_insumo INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre_insumo TEXT NOT NULL UNIQUE,
        unidad_medida TEXT NOT NULL CHECK (unidad_medida IN ('Pieza', 'Litro', 'Kilogramo', 'Caja')),
        stock_minimo REAL NOT NULL DEFAULT 10.00 CHECK (stock_minimo >= 0)
    );

    CREATE TABLE lotes_insumo (
        id_lote_insumo INTEGER PRIMARY KEY AUTOINCREMENT,
        id_insumo INTEGER NOT NULL,
        codigo_proveedor_lote TEXT NOT NULL UNIQUE,
        proveedor TEXT NOT NULL,
        fecha_recepcion TEXT NOT NULL,
        cantidad_disponible REAL NOT NULL CHECK (cantidad_disponible >= 0),
        FOREIGN KEY (id_insumo) REFERENCES insumos(id_insumo)
            ON DELETE RESTRICT ON UPDATE CASCADE
    );

    CREATE TABLE lotes_produccion (
        id_lote INTEGER PRIMARY KEY AUTOINCREMENT,
        codigo_lote TEXT NOT NULL UNIQUE,
        id_modelo INTEGER NOT NULL,
        fecha_inicio TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        fecha_fin TEXT NULL,
        cantidad_inicial INTEGER NOT NULL CHECK (cantidad_inicial > 0),
        estado TEXT NOT NULL DEFAULT 'En Proceso' CHECK (estado IN ('En Proceso', 'Completado', 'Detenido', 'Cancelado')),
        CHECK (fecha_fin IS NULL OR fecha_fin >= fecha_inicio),
        FOREIGN KEY (id_modelo) REFERENCES modelos_esfera(id_modelo)
            ON DELETE RESTRICT ON UPDATE CASCADE
    );

    CREATE TABLE lote_insumo_uso (
        id_uso INTEGER PRIMARY KEY AUTOINCREMENT,
        id_lote INTEGER NOT NULL,
        id_lote_insumo INTEGER NOT NULL,
        cantidad_usada REAL NOT NULL CHECK (cantidad_usada > 0),
        fecha_uso TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (id_lote) REFERENCES lotes_produccion(id_lote)
            ON DELETE RESTRICT ON UPDATE CASCADE,
        FOREIGN KEY (id_lote_insumo) REFERENCES lotes_insumo(id_lote_insumo)
            ON DELETE RESTRICT ON UPDATE CASCADE
    );

    CREATE TABLE inspecciones_calidad (
        id_inspeccion INTEGER PRIMARY KEY AUTOINCREMENT,
        id_lote INTEGER NOT NULL,
        id_etapa INTEGER NOT NULL,
        id_artesano INTEGER NOT NULL,
        fecha_inspeccion TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        cantidad_entrada INTEGER NOT NULL CHECK (cantidad_entrada >= 0),
        cantidad_aprobada INTEGER NOT NULL CHECK (cantidad_aprobada >= 0),
        cantidad_merma INTEGER NOT NULL DEFAULT 0 CHECK (cantidad_merma >= 0),
        cantidad_retrabajo INTEGER NOT NULL DEFAULT 0 CHECK (cantidad_retrabajo >= 0),
        observaciones TEXT NULL,
        UNIQUE (id_lote, id_etapa),
        CHECK (cantidad_entrada = cantidad_aprobada + cantidad_merma + cantidad_retrabajo),
        FOREIGN KEY (id_lote) REFERENCES lotes_produccion(id_lote) ON DELETE RESTRICT ON UPDATE CASCADE,
        FOREIGN KEY (id_etapa) REFERENCES etapas_produccion(id_etapa) ON DELETE RESTRICT ON UPDATE CASCADE,
        FOREIGN KEY (id_artesano) REFERENCES artesanos(id_artesano) ON DELETE RESTRICT ON UPDATE CASCADE
    );

    CREATE TABLE detalle_defectos (
        id_detalle INTEGER PRIMARY KEY AUTOINCREMENT,
        id_inspeccion INTEGER NOT NULL,
        id_defecto INTEGER NOT NULL,
        cantidad_afectada INTEGER NOT NULL CHECK (cantidad_afectada > 0),
        accion_tomada TEXT NOT NULL CHECK (accion_tomada IN ('Descarte (Merma)', 'Retrabajo', 'Segunda Calidad')),
        FOREIGN KEY (id_inspeccion) REFERENCES inspecciones_calidad(id_inspeccion) ON DELETE CASCADE ON UPDATE CASCADE,
        FOREIGN KEY (id_defecto) REFERENCES tipos_defecto(id_defecto) ON DELETE RESTRICT ON UPDATE CASCADE
    );

    CREATE TABLE clientes (
        id_cliente INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre_comercial TEXT NOT NULL,
        ciudad TEXT NOT NULL,
        telefono TEXT NOT NULL
    );

    CREATE TABLE envios_lote (
        id_envio INTEGER PRIMARY KEY AUTOINCREMENT,
        id_lote INTEGER NOT NULL,
        id_cliente INTEGER NOT NULL,
        fecha_envio TEXT NOT NULL,
        cajas_enviadas INTEGER NOT NULL CHECK (cajas_enviadas > 0),
        reclamo_registrado INTEGER NOT NULL DEFAULT 0 CHECK (reclamo_registrado IN (0, 1)),
        FOREIGN KEY (id_lote) REFERENCES lotes_produccion(id_lote) ON DELETE RESTRICT ON UPDATE CASCADE,
        FOREIGN KEY (id_cliente) REFERENCES clientes(id_cliente) ON DELETE RESTRICT ON UPDATE CASCADE
    );
    """
    conn.executescript(ddl)


def cargar_datos(conn: sqlite3.Connection) -> None:
    """2. Carga de datos de ejemplo respetando llaves foráneas."""
    inserts = """
    INSERT INTO etapas_produccion (orden_etapa, nombre_etapa, descripcion_control) VALUES
    (1, 'Soplado', 'Calibrador de diámetro y revisión de grosor a contraluz'),
    (2, 'Plateado', 'Cobertura interna homogénea de nitrato de plata'),
    (3, 'Pintado', 'Igualación de tono contra muestra patrón'),
    (4, 'Decorado', 'Fijación de diamantina y simetría de trazo'),
    (5, 'Corte y Casquillo', 'Corte limpio de caña y prueba de tirón de arillo'),
    (6, 'Empaque', 'Conteo exacto, separadores y etiqueta de lote');

    INSERT INTO modelos_esfera (codigo_modelo, nombre, diametro_cm, acabado, precio_unitario) VALUES
    ('E08-ROJ', 'Esfera Clásica Roja 8cm', 8.0, 'Brillante', 28.50),
    ('E10-DOR', 'Esfera Navideña Dorada 10cm', 10.0, 'Decorado a mano', 45.00),
    ('E06-AZU', 'Esfera Mate Azul 6cm', 6.0, 'Mate', 22.00);

    INSERT INTO artesanos (codigo_artesano, nombre, apellido, especialidad, fecha_ingreso) VALUES
    ('JM01', 'José', 'Martínez', 'Soplado', '2021-03-15'),
    ('ML02', 'María', 'López', 'Plateado', '2022-06-01'),
    ('CR03', 'Carlos', 'Ramírez', 'Pintado', '2020-09-10'),
    ('AG04', 'Ana', 'Gómez', 'Decorado', '2023-01-20'),
    ('LP05', 'Luis', 'Pérez', 'Corte/Empaque', '2021-11-05');

    INSERT INTO tipos_defecto (nombre_defecto, severidad, id_etapa_origen) VALUES
    ('Vidrio demasiado delgado', 'Crítico', 1),
    ('Manchas negras de plata', 'Mayor', 2),
    ('Escurrimiento de laca', 'Menor', 3),
    ('Diamantina desprendida', 'Menor', 4),
    ('Cuello astillado', 'Crítico', 5),
    ('Caja fracturada', 'Mayor', 6);

    INSERT INTO insumos (nombre_insumo, unidad_medida, stock_minimo) VALUES
    ('Tubo de vidrio 22mm', 'Caja', 15.00),
    ('Nitrato de plata puro', 'Litro', 5.00),
    ('Laca rojo carmín', 'Litro', 8.00);

    INSERT INTO lotes_insumo (id_insumo, codigo_proveedor_lote, proveedor, fecha_recepcion, cantidad_disponible) VALUES
    (1, 'VID-2026-01', 'Vidrios del Centro', '2026-10-01', 40.00),
    (2, 'NIT-2026-09', 'Químicos Michoacán', '2026-10-05', 4.00),
    (3, 'LAC-2026-14', 'Pinturas Artesanales SA', '2026-10-10', 25.00);

    INSERT INTO lotes_produccion (codigo_lote, id_modelo, fecha_inicio, fecha_fin, cantidad_inicial, estado) VALUES
    ('261101-E08-JM-L01', 1, '2026-11-01 08:00:00', '2026-11-02 16:00:00', 100, 'Completado'),
    ('261102-E10-JM-L02', 2, '2026-11-02 08:30:00', '2026-11-04 17:00:00', 80, 'Completado'),
    ('261110-E06-JM-L03', 3, '2026-11-10 09:00:00', NULL, 120, 'En Proceso');

    INSERT INTO lote_insumo_uso (id_lote, id_lote_insumo, cantidad_usada) VALUES
    (1, 1, 2.00), (1, 2, 0.50), (1, 3, 1.20),
    (2, 1, 2.50), (2, 2, 0.60);

    INSERT INTO inspecciones_calidad (id_lote, id_etapa, id_artesano, fecha_inspeccion, cantidad_entrada, cantidad_aprobada, cantidad_merma, cantidad_retrabajo) VALUES
    (1, 1, 1, '2026-11-01 10:00:00', 100, 95, 5, 0),
    (1, 2, 2, '2026-11-01 13:00:00', 95, 90, 3, 2),
    (1, 3, 3, '2026-11-01 16:00:00', 92, 90, 0, 2),
    (1, 4, 4, '2026-11-02 10:00:00', 92, 91, 1, 0),
    (1, 5, 5, '2026-11-02 13:00:00', 91, 89, 2, 0),
    (1, 6, 5, '2026-11-02 15:30:00', 89, 89, 0, 0),
    (2, 1, 1, '2026-11-02 11:00:00', 80, 72, 8, 0),
    (2, 2, 2, '2026-11-02 15:00:00', 72, 68, 4, 0);

    INSERT INTO detalle_defectos (id_inspeccion, id_defecto, cantidad_afectada, accion_tomada) VALUES
    (1, 1, 5, 'Descarte (Merma)'),
    (2, 2, 3, 'Descarte (Merma)'),
    (2, 2, 2, 'Retrabajo'),
    (3, 3, 2, 'Retrabajo'),
    (5, 5, 2, 'Descarte (Merma)'),
    (7, 1, 8, 'Descarte (Merma)'),
    (8, 2, 4, 'Descarte (Merma)');

    INSERT INTO clientes (nombre_comercial, ciudad, telefono) VALUES
    ('Galería Navideña CDMX', 'Ciudad de México', '5512345678'),
    ('Artesanías Morelia', 'Morelia', '4439876543');

    INSERT INTO envios_lote (id_lote, id_cliente, fecha_envio, cajas_enviadas, reclamo_registrado) VALUES
    (1, 1, '2026-11-05', 14, 0),
    (2, 2, '2026-11-06', 10, 1);
    """
    conn.executescript(inserts)


def ejecutar_consultas(conn: sqlite3.Connection) -> None:
    """3. Consultas DML analíticas mostradas con pandas."""
    consultas = {
        "CONSULTA 1: Tarjeta viajera del lote 261101-E08-JM-L01": """
            SELECT lp.codigo_lote, ep.orden_etapa, ep.nombre_etapa,
                   a.nombre || ' ' || a.apellido AS artesano,
                   ic.fecha_inspeccion, ic.cantidad_entrada, ic.cantidad_aprobada,
                   ic.cantidad_merma, ic.cantidad_retrabajo
            FROM lotes_produccion lp
            INNER JOIN inspecciones_calidad ic ON lp.id_lote = ic.id_lote
            INNER JOIN etapas_produccion ep ON ic.id_etapa = ep.id_etapa
            INNER JOIN artesanos a ON ic.id_artesano = a.id_artesano
            WHERE lp.codigo_lote = '261101-E08-JM-L01'
            ORDER BY ep.orden_etapa;
        """,
        "CONSULTA 2: Porcentaje de merma por etapa": """
            SELECT ep.orden_etapa, ep.nombre_etapa,
                   SUM(ic.cantidad_entrada) AS total_entrada,
                   SUM(ic.cantidad_merma) AS total_merma,
                   ROUND((CAST(SUM(ic.cantidad_merma) AS REAL) / SUM(ic.cantidad_entrada)) * 100, 2) AS pct_merma
            FROM etapas_produccion ep
            LEFT JOIN inspecciones_calidad ic ON ep.id_etapa = ic.id_etapa
            GROUP BY ep.id_etapa, ep.orden_etapa, ep.nombre_etapa
            ORDER BY pct_merma DESC;
        """,
        "CONSULTA 3: Rendimiento de primera calidad (FPY) por modelo": """
            SELECT me.codigo_modelo, me.nombre,
                   SUM(ic.cantidad_entrada) AS piezas_evaluadas,
                   SUM(ic.cantidad_aprobada) AS aprobadas_primera,
                   ROUND((CAST(SUM(ic.cantidad_aprobada) AS REAL) / SUM(ic.cantidad_entrada)) * 100, 2) AS fpy_porcentaje
            FROM modelos_esfera me
            INNER JOIN lotes_produccion lp ON me.id_modelo = lp.id_modelo
            INNER JOIN inspecciones_calidad ic ON lp.id_lote = ic.id_lote
            GROUP BY me.id_modelo, me.codigo_modelo, me.nombre
            ORDER BY fpy_porcentaje DESC;
        """,
        "CONSULTA 4: Pareto de defectos": """
            SELECT td.nombre_defecto, td.severidad, ep.nombre_etapa AS etapa_origen,
                   SUM(dd.cantidad_afectada) AS total_piezas_afectadas,
                   COUNT(DISTINCT dd.id_inspeccion) AS incidencias
            FROM tipos_defecto td
            INNER JOIN etapas_produccion ep ON td.id_etapa_origen = ep.id_etapa
            INNER JOIN detalle_defectos dd ON td.id_defecto = dd.id_defecto
            GROUP BY td.id_defecto, td.nombre_defecto, td.severidad, ep.nombre_etapa
            ORDER BY total_piezas_afectadas DESC;
        """,
        "CONSULTA 5: Ranking de calidad de artesanos": """
            SELECT a.codigo_artesano, a.nombre || ' ' || a.apellido AS artesano, a.especialidad,
                   SUM(ic.cantidad_aprobada) AS total_aprobadas,
                   SUM(ic.cantidad_merma) AS total_merma,
                   ROUND((CAST(SUM(ic.cantidad_aprobada) AS REAL) / SUM(ic.cantidad_entrada)) * 100, 2) AS tasa_exito,
                   DENSE_RANK() OVER (ORDER BY (CAST(SUM(ic.cantidad_aprobada) AS REAL) / SUM(ic.cantidad_entrada)) DESC) AS ranking_calidad
            FROM artesanos a
            INNER JOIN inspecciones_calidad ic ON a.id_artesano = ic.id_artesano
            GROUP BY a.id_artesano, a.codigo_artesano, a.nombre, a.apellido, a.especialidad
            ORDER BY ranking_calidad, a.codigo_artesano;
        """,
        "CONSULTA 6: Trazabilidad del insumo NIT-2026-09 hasta el cliente": """
            SELECT li.codigo_proveedor_lote, i.nombre_insumo, lp.codigo_lote,
                   lp.estado, COALESCE(c.nombre_comercial, 'En almacén / Taller') AS ubicacion_cliente,
                   el.fecha_envio
            FROM lotes_insumo li
            INNER JOIN insumos i ON li.id_insumo = i.id_insumo
            INNER JOIN lote_insumo_uso liu ON li.id_lote_insumo = liu.id_lote_insumo
            INNER JOIN lotes_produccion lp ON liu.id_lote = lp.id_lote
            LEFT JOIN envios_lote el ON lp.id_lote = el.id_lote
            LEFT JOIN clientes c ON el.id_cliente = c.id_cliente
            WHERE li.codigo_proveedor_lote = 'NIT-2026-09'
            ORDER BY lp.codigo_lote;
        """,
        "CONSULTA 7: Pérdida económica estimada por modelo": """
            SELECT me.nombre AS modelo, me.precio_unitario,
                   SUM(ic.cantidad_merma) AS unidades_perdidas,
                   ROUND(SUM(ic.cantidad_merma) * me.precio_unitario, 2) AS perdida_estimada_mxn
            FROM modelos_esfera me
            INNER JOIN lotes_produccion lp ON me.id_modelo = lp.id_modelo
            INNER JOIN inspecciones_calidad ic ON lp.id_lote = ic.id_lote
            GROUP BY me.id_modelo, me.nombre, me.precio_unitario
            HAVING unidades_perdidas > 0
            ORDER BY perdida_estimada_mxn DESC;
        """,
    }

    for titulo, query in consultas.items():
        print(f"\n{'=' * 75}\n{titulo}\n{'=' * 75}")
        df = pd.read_sql_query(query, conn)
        print(df.to_string(index=False))


def registrar_inspeccion_transaccion(
    conn: sqlite3.Connection,
    id_lote: int,
    id_etapa: int,
    id_artesano: int,
    entrada: int,
    aprobada: int,
    merma: int,
    retrabajo: int,
) -> None:
    """4. Transacción ACID con control de errores (COMMIT / ROLLBACK)."""
    try:
        conn.execute("BEGIN;")
        conn.execute(
            """
            INSERT INTO inspecciones_calidad
            (id_lote, id_etapa, id_artesano, cantidad_entrada, cantidad_aprobada, cantidad_merma, cantidad_retrabajo)
            VALUES (?, ?, ?, ?, ?, ?, ?);
            """,
            (id_lote, id_etapa, id_artesano, entrada, aprobada, merma, retrabajo),
        )
        conn.commit()
        print(f"[ÉXITO] Inspección registrada para lote {id_lote}, etapa {id_etapa}.")
    except sqlite3.IntegrityError as e:
        conn.rollback()
        print(f"[ROLLBACK] Error de integridad detectado y revertido: {e}")


def aplicar_optimizacion(conn: sqlite3.Connection) -> None:
    """5. Optimización: creación de índices para acelerar consultas frecuentes."""
    conn.executescript(
        """
        CREATE INDEX IF NOT EXISTS idx_insp_lote_etapa ON inspecciones_calidad(id_lote, id_etapa);
        CREATE INDEX IF NOT EXISTS idx_uso_lote_insumo ON lote_insumo_uso(id_lote_insumo);
        CREATE INDEX IF NOT EXISTS idx_envios_lote ON envios_lote(id_lote);
        """
    )
    print("\n[OPTIMIZACIÓN] Índices creados correctamente.")


def main() -> None:
    conn = conectar_bd(DB_PATH)
    try:
        crear_esquema(conn)
        cargar_datos(conn)
        ejecutar_consultas(conn)

        print(f"\n{'=' * 75}\nPRUEBAS DE TRANSACCIÓN (ÉXITO Y ERROR)\n{'=' * 75}")
        # Caso 1: Éxito (lote 3, etapa 1: 120 = 115 + 5 + 0)
        registrar_inspeccion_transaccion(conn, 3, 1, 1, 120, 115, 5, 0)
        # Caso 2: Error provocado (balance incorrecto: 115 != 100 + 5 + 0)
        registrar_inspeccion_transaccion(conn, 3, 2, 2, 115, 100, 5, 0)

        aplicar_optimizacion(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()