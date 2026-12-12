"""Utilidades para imprimir resultados como tablas de texto en la terminal."""


def _formatear(valor) -> str:
    """Convierte un valor a texto: None se muestra como NULL (igual que MySQL)."""
    if valor is None:
        return "NULL"
    if isinstance(valor, float):
        # Dos decimales, como las columnas DECIMAL(10,2) del script original
        return f"{valor:.2f}"
    return str(valor)


def imprimir_titulo(texto: str) -> None:
    """Imprime un encabezado visible para separar cada bloque de resultados."""
    print()
    print("=" * len(texto))
    print(texto)
    print("=" * len(texto))


def imprimir_tabla(columnas: list[str], filas: list[tuple]) -> None:
    """Imprime filas como tabla con bordes, ajustando el ancho de cada columna."""
    texto = [[_formatear(v) for v in fila] for fila in filas]
    anchos = [len(c) for c in columnas]
    for fila in texto:
        anchos = [max(a, len(v)) for a, v in zip(anchos, fila)]

    separador = "+" + "+".join("-" * (a + 2) for a in anchos) + "+"
    print(separador)
    print("| " + " | ".join(c.ljust(a) for c, a in zip(columnas, anchos)) + " |")
    print(separador)
    for fila in texto:
        print("| " + " | ".join(v.ljust(a) for v, a in zip(fila, anchos)) + " |")
    print(separador)
    print(f"({len(filas)} fila{'s' if len(filas) != 1 else ''})")


def ejecutar_e_imprimir(conn, titulo: str, sql: str, parametros: tuple = ()) -> list[tuple]:
    """Ejecuta una consulta, imprime su título y su tabla, y devuelve las filas."""
    imprimir_titulo(titulo)
    cursor = conn.execute(sql, parametros)
    columnas = [d[0] for d in cursor.description]
    filas = cursor.fetchall()
    imprimir_tabla(columnas, filas)
    return filas
