"""Sección 6. Pruebas ANTES y DESPUÉS de la transacción.

Las pruebas se ejecutan en orden y cada una parte del estado que dejó la
anterior. La vista vw_estado_prueba muestra el inventario y el lote 3.
"""

from .reporte import ejecutar_e_imprimir, imprimir_tabla, imprimir_titulo
from .transaccion import registrar_inspeccion_con_insumo

VISTA_ESTADO = """
    CREATE VIEW vw_estado_prueba AS
    SELECT
      (SELECT cantidad_disponible FROM lotes_insumo WHERE id_lote_insumo = 1) AS stock_vidrio,
      (SELECT cantidad_disponible FROM lotes_insumo WHERE id_lote_insumo = 2) AS stock_nitrato,
      (SELECT cantidad_disponible FROM lotes_insumo WHERE id_lote_insumo = 3) AS stock_laca,
      (SELECT COUNT(*) FROM inspecciones_calidad WHERE id_lote = 3) AS inspecciones_lote3,
      (SELECT COUNT(*) FROM lote_insumo_uso WHERE id_lote = 3)      AS usos_lote3,
      (SELECT estado FROM lotes_produccion WHERE id_lote = 3)       AS estado_lote3,
      (SELECT CASE WHEN fecha_fin IS NULL THEN 'No' ELSE 'Sí' END
         FROM lotes_produccion WHERE id_lote = 3)                   AS cerrado_lote3
"""

# (titulo_antes, titulo_despues, argumentos de la transacción, éxito esperado)
# Argumentos: lote, etapa, artesano, entrada, aprobada, merma, retrabajo,
#             lote_insumo, cantidad_insumo
PRUEBAS = [
    ("PRUEBA 1 - ANTES (caso exitoso)",
     "PRUEBA 1 - DESPUÉS (el stock de vidrio baja a 37.50 y aparece 1 inspección)",
     (3, 1, 1, 120, 114, 6, 0, 1, 2.50), True),
    ("PRUEBA 2 - ANTES (stock insuficiente: se piden 10.00 L de nitrato y hay 4.00)",
     "PRUEBA 2 - DESPUÉS (sin cambios: hubo ROLLBACK)",
     (3, 2, 2, 114, 110, 4, 0, 2, 10.00), False),
    ("PRUEBA 3 - ANTES (viola chk_balance_piezas: 100 + 4 + 0 no suman 114)",
     "PRUEBA 3 - DESPUÉS (sin cambios: hubo ROLLBACK)",
     (3, 2, 2, 114, 100, 4, 0, 3, 1.00), False),
    ("PRUEBA 4 - ANTES (viola uq_lote_etapa: se repite la etapa 1 del lote 3)",
     "PRUEBA 4 - DESPUÉS (el vidrio sigue en 37.50: no se descuenta dos veces)",
     (3, 1, 1, 120, 114, 6, 0, 1, 2.50), False),
    ("PRUEBA 5 - ANTES (cierre automático del lote en la etapa 6, Empaque)",
     "PRUEBA 5 - DESPUÉS (laca 24.00, lote 3 Completado y cerrado)",
     (3, 6, 5, 100, 100, 0, 0, 3, 1.00), True),
]


def ejecutar_pruebas(conn) -> list[dict]:
    """Ejecuta las 5 pruebas y devuelve un resumen de cada una."""
    conn.execute("DROP VIEW IF EXISTS vw_estado_prueba")
    conn.execute(VISTA_ESTADO)
    consulta_estado = "SELECT * FROM vw_estado_prueba"

    resumen = []
    for titulo_antes, titulo_despues, argumentos, esperado in PRUEBAS:
        antes = ejecutar_e_imprimir(conn, titulo_antes, consulta_estado)[0]
        resultado = registrar_inspeccion_con_insumo(conn, *argumentos)

        imprimir_titulo("Mensaje devuelto por la transacción")
        filas = [(resultado.mensaje,)]
        if resultado.detalle:
            filas.append((f"Detalle SQLite: {resultado.detalle}",))
        imprimir_tabla(["mensaje"], filas)

        despues = ejecutar_e_imprimir(conn, titulo_despues, consulta_estado)[0]
        resumen.append({
            "prueba": titulo_antes.split(" - ")[0],
            "esperado": esperado,
            "obtenido": resultado.exito,
            "sin_cambios": antes == despues,
        })

    imprimir_titulo("RESUMEN DE PRUEBAS")
    imprimir_tabla(
        ["prueba", "resultado_esperado", "resultado_obtenido", "estado_sin_cambios", "veredicto"],
        [(r["prueba"],
          "COMMIT" if r["esperado"] else "ROLLBACK",
          "COMMIT" if r["obtenido"] else "ROLLBACK",
          "Sí" if r["sin_cambios"] else "No",
          "CORRECTO" if r["esperado"] == r["obtenido"] and r["sin_cambios"] != r["esperado"]
          else "REVISAR")
         for r in resumen],
    )
    return resumen
