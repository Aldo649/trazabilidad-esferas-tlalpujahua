"""Sección 3. Las 15 consultas DML del sistema.

Nota de traducción: en SQLite la división entre dos enteros es entera
(5 / 100 = 0). Por eso los porcentajes se calculan como 100.0 * a / b, lo
que fuerza aritmética decimal y reproduce el resultado de MySQL.
"""

CONSULTAS = [
    (
        "CONSULTA 1: Tarjeta viajera del lote 261101-E08-JM-L01 (recorrido por etapas)",
        """
        SELECT lp.codigo_lote, ep.orden_etapa, ep.nombre_etapa,
               a.nombre || ' ' || a.apellido AS artesano,
               ic.fecha_inspeccion, ic.cantidad_entrada, ic.cantidad_aprobada,
               ic.cantidad_merma, ic.cantidad_retrabajo
        FROM lotes_produccion lp
        INNER JOIN inspecciones_calidad ic ON lp.id_lote = ic.id_lote
        INNER JOIN etapas_produccion ep    ON ic.id_etapa = ep.id_etapa
        INNER JOIN artesanos a             ON ic.id_artesano = a.id_artesano
        WHERE lp.codigo_lote = ?
        ORDER BY ep.orden_etapa
        """,
        ("261101-E08-JM-L01",),
    ),
    (
        "CONSULTA 2: Porcentaje de merma por etapa (de mayor a menor)",
        """
        SELECT ep.orden_etapa, ep.nombre_etapa,
               SUM(ic.cantidad_entrada) AS total_entrada,
               SUM(ic.cantidad_merma)   AS total_merma,
               ROUND(100.0 * SUM(ic.cantidad_merma) / SUM(ic.cantidad_entrada), 2) AS pct_merma
        FROM etapas_produccion ep
        LEFT JOIN inspecciones_calidad ic ON ep.id_etapa = ic.id_etapa
        GROUP BY ep.id_etapa, ep.orden_etapa, ep.nombre_etapa
        ORDER BY pct_merma DESC
        """,
        (),
    ),
    (
        "CONSULTA 3: Rendimiento de primera calidad (FPY) por modelo",
        """
        SELECT me.codigo_modelo, me.nombre,
               SUM(ic.cantidad_entrada)  AS piezas_evaluadas,
               SUM(ic.cantidad_aprobada) AS aprobadas_primera,
               ROUND(100.0 * SUM(ic.cantidad_aprobada) / SUM(ic.cantidad_entrada), 2) AS fpy_porcentaje
        FROM modelos_esfera me
        INNER JOIN lotes_produccion lp     ON me.id_modelo = lp.id_modelo
        INNER JOIN inspecciones_calidad ic ON lp.id_lote = ic.id_lote
        GROUP BY me.id_modelo, me.codigo_modelo, me.nombre
        ORDER BY fpy_porcentaje DESC
        """,
        (),
    ),
    (
        "CONSULTA 4: Pareto de defectos (piezas afectadas e incidencias)",
        """
        SELECT td.nombre_defecto, td.severidad, ep.nombre_etapa AS etapa_origen,
               SUM(dd.cantidad_afectada)        AS total_piezas_afectadas,
               COUNT(DISTINCT dd.id_inspeccion) AS incidencias
        FROM tipos_defecto td
        INNER JOIN etapas_produccion ep ON td.id_etapa_origen = ep.id_etapa
        INNER JOIN detalle_defectos dd  ON td.id_defecto = dd.id_defecto
        GROUP BY td.id_defecto, td.nombre_defecto, td.severidad, ep.nombre_etapa
        ORDER BY total_piezas_afectadas DESC
        """,
        (),
    ),
    (
        "CONSULTA 5: Ranking de calidad de artesanos (función de ventana)",
        """
        SELECT a.codigo_artesano, a.nombre || ' ' || a.apellido AS artesano, a.especialidad,
               SUM(ic.cantidad_aprobada) AS total_aprobadas,
               SUM(ic.cantidad_merma)    AS total_merma,
               ROUND(100.0 * SUM(ic.cantidad_aprobada) / SUM(ic.cantidad_entrada), 2) AS tasa_exito,
               DENSE_RANK() OVER (
                   ORDER BY 1.0 * SUM(ic.cantidad_aprobada) / SUM(ic.cantidad_entrada) DESC
               ) AS ranking_calidad
        FROM artesanos a
        INNER JOIN inspecciones_calidad ic ON a.id_artesano = ic.id_artesano
        GROUP BY a.id_artesano, a.codigo_artesano, a.nombre, a.apellido, a.especialidad
        ORDER BY ranking_calidad, a.codigo_artesano
        """,
        (),
    ),
    (
        "CONSULTA 6: Trazabilidad del lote de insumo NIT-2026-09 hasta el cliente",
        """
        SELECT li.codigo_proveedor_lote, i.nombre_insumo, lp.codigo_lote, lp.estado,
               COALESCE(c.nombre_comercial, 'En almacén / Taller') AS ubicacion_cliente,
               el.fecha_envio
        FROM lotes_insumo li
        INNER JOIN insumos i           ON li.id_insumo = i.id_insumo
        INNER JOIN lote_insumo_uso liu ON li.id_lote_insumo = liu.id_lote_insumo
        INNER JOIN lotes_produccion lp ON liu.id_lote = lp.id_lote
        LEFT JOIN envios_lote el       ON lp.id_lote = el.id_lote
        LEFT JOIN clientes c           ON el.id_cliente = c.id_cliente
        WHERE li.codigo_proveedor_lote = ?
        ORDER BY lp.codigo_lote
        """,
        ("NIT-2026-09",),
    ),
    (
        "CONSULTA 7: Pérdida económica estimada por modelo",
        """
        SELECT me.nombre AS modelo, me.precio_unitario,
               SUM(ic.cantidad_merma) AS unidades_perdidas,
               ROUND(SUM(ic.cantidad_merma) * me.precio_unitario, 2) AS perdida_estimada_mxn
        FROM modelos_esfera me
        INNER JOIN lotes_produccion lp     ON me.id_modelo = lp.id_modelo
        INNER JOIN inspecciones_calidad ic ON lp.id_lote = ic.id_lote
        GROUP BY me.id_modelo, me.nombre, me.precio_unitario
        HAVING SUM(ic.cantidad_merma) > 0
        ORDER BY perdida_estimada_mxn DESC
        """,
        (),
    ),
    (
        "CONSULTA 8: Lotes más lentos que el promedio (subconsulta)",
        # TIMESTAMPDIFF(HOUR, a, b) de MySQL se reproduce con julianday():
        # (días de diferencia) * 24, truncado a entero.
        """
        SELECT codigo_lote, fecha_inicio, fecha_fin,
               CAST((julianday(fecha_fin) - julianday(fecha_inicio)) * 24 AS INTEGER) AS horas_fabricacion
        FROM lotes_produccion
        WHERE fecha_fin IS NOT NULL
          AND CAST((julianday(fecha_fin) - julianday(fecha_inicio)) * 24 AS INTEGER) > (
              SELECT AVG(CAST((julianday(fecha_fin) - julianday(fecha_inicio)) * 24 AS INTEGER))
              FROM lotes_produccion
              WHERE fecha_fin IS NOT NULL
          )
        """,
        (),
    ),
    (
        "CONSULTA 9: Diagnóstico por etapa (descarte o retrabajo)",
        """
        SELECT ep.nombre_etapa,
               SUM(ic.cantidad_merma)     AS merma_definitiva,
               SUM(ic.cantidad_retrabajo) AS piezas_retrabajadas,
               CASE
                   WHEN SUM(ic.cantidad_merma) > SUM(ic.cantidad_retrabajo) THEN 'Predomina Descarte'
                   WHEN SUM(ic.cantidad_retrabajo) > SUM(ic.cantidad_merma) THEN 'Predomina Retrabajo'
                   ELSE 'Equilibrado / Sin fallas'
               END AS diagnostico_etapa
        FROM etapas_produccion ep
        LEFT JOIN inspecciones_calidad ic ON ep.id_etapa = ic.id_etapa
        GROUP BY ep.id_etapa, ep.nombre_etapa
        ORDER BY ep.id_etapa
        """,
        (),
    ),
    (
        "CONSULTA 10: Producción acumulada en el tiempo (función de ventana)",
        """
        SELECT date(fecha_inicio) AS dia, codigo_lote, cantidad_inicial,
               SUM(cantidad_inicial) OVER (
                   ORDER BY fecha_inicio ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
               ) AS acumulado_piezas
        FROM lotes_produccion
        ORDER BY fecha_inicio
        """,
        (),
    ),
    (
        "CONSULTA 11: Clientes en riesgo (merma mayor a 10% o con reclamo)",
        """
        SELECT c.nombre_comercial, c.ciudad, lp.codigo_lote, el.reclamo_registrado,
               ROUND(100.0 * SUM(ic.cantidad_merma) / lp.cantidad_inicial, 2) AS pct_merma_lote
        FROM clientes c
        INNER JOIN envios_lote el          ON c.id_cliente = el.id_cliente
        INNER JOIN lotes_produccion lp     ON el.id_lote = lp.id_lote
        INNER JOIN inspecciones_calidad ic ON lp.id_lote = ic.id_lote
        GROUP BY c.id_cliente, c.nombre_comercial, c.ciudad, lp.id_lote,
                 lp.codigo_lote, lp.cantidad_inicial, el.reclamo_registrado
        HAVING 100.0 * SUM(ic.cantidad_merma) / lp.cantidad_inicial > 10
            OR el.reclamo_registrado = 1
        ORDER BY lp.codigo_lote
        """,
        (),
    ),
    (
        "CONSULTA 12: Eficiencia por especialidad (CTE)",
        """
        WITH resumen_artesano AS (
            SELECT a.especialidad,
                   SUM(ic.cantidad_entrada)  AS entrada,
                   SUM(ic.cantidad_aprobada) AS aprobada
            FROM artesanos a
            INNER JOIN inspecciones_calidad ic ON a.id_artesano = ic.id_artesano
            GROUP BY a.especialidad
        )
        SELECT especialidad, entrada, aprobada,
               ROUND(100.0 * aprobada / entrada, 2) AS eficiencia_pct
        FROM resumen_artesano
        ORDER BY eficiencia_pct ASC
        """,
        (),
    ),
    (
        "CONSULTA 13: Insumos por debajo del stock mínimo",
        """
        SELECT i.nombre_insumo, i.unidad_medida, i.stock_minimo,
               COALESCE(SUM(li.cantidad_disponible), 0) AS stock_total_actual,
               i.stock_minimo - COALESCE(SUM(li.cantidad_disponible), 0) AS faltante_reposicion
        FROM insumos i
        LEFT JOIN lotes_insumo li ON i.id_insumo = li.id_insumo
        GROUP BY i.id_insumo, i.nombre_insumo, i.unidad_medida, i.stock_minimo
        HAVING COALESCE(SUM(li.cantidad_disponible), 0) < i.stock_minimo
        """,
        (),
    ),
    (
        "CONSULTA 14: Modelos que nunca han tenido un defecto crítico",
        """
        SELECT me.codigo_modelo, me.nombre
        FROM modelos_esfera me
        WHERE NOT EXISTS (
            SELECT 1
            FROM lotes_produccion lp
            INNER JOIN inspecciones_calidad ic ON lp.id_lote = ic.id_lote
            INNER JOIN detalle_defectos dd     ON ic.id_inspeccion = dd.id_inspeccion
            INNER JOIN tipos_defecto td        ON dd.id_defecto = td.id_defecto
            WHERE lp.id_modelo = me.id_modelo
              AND td.severidad = 'Crítico'
        )
        """,
        (),
    ),
    (
        "CONSULTA 15: Aprovechamiento de cada lote",
        """
        SELECT lp.codigo_lote, me.nombre AS modelo, lp.estado, lp.cantidad_inicial,
               COALESCE(SUM(ic.cantidad_merma), 0) AS merma_acumulada,
               lp.cantidad_inicial - COALESCE(SUM(ic.cantidad_merma), 0) AS piezas_netas_restantes,
               ROUND(100.0 * (lp.cantidad_inicial - COALESCE(SUM(ic.cantidad_merma), 0))
                     / lp.cantidad_inicial, 2) AS aprovechamiento_pct
        FROM lotes_produccion lp
        INNER JOIN modelos_esfera me ON lp.id_modelo = me.id_modelo
        LEFT JOIN inspecciones_calidad ic ON lp.id_lote = ic.id_lote
        GROUP BY lp.id_lote, lp.codigo_lote, me.nombre, lp.estado, lp.cantidad_inicial
        ORDER BY lp.fecha_inicio DESC
        """,
        (),
    ),
]
