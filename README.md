# Trazabilidad de producción de esferas navideñas (Tlalpujahua)

Sistema de base de datos que registra el recorrido completo de cada lote de esferas de vidrio soplado, desde el lote de insumo que compró el taller hasta el cliente que recibió las cajas. Es la versión en **Python + SQLite** del trabajo final de *Administración de Bases de Datos*, originalmente escrito en MySQL.

## Objetivo

Que un taller artesanal de Tlalpujahua, Michoacán, pueda responder con una sola consulta preguntas que hoy se contestan revisando libretas: en qué etapa se pierden más piezas, qué artesano tiene mejor rendimiento, cuánto dinero se va en merma, qué clientes recibieron esferas hechas con un lote de insumo defectuoso y qué insumos hay que volver a pedir. Además, garantizar que el inventario nunca quede inconsistente cuando se registra una inspección (transacciones con `COMMIT`/`ROLLBACK`).

El fundamento teórico, matemático y metodológico completo está en [`docs/documento_teorico.pdf`](docs/documento_teorico.pdf) (fuente en Markdown: [`docs/documento_teorico.md`](docs/documento_teorico.md)).

## Contenido del repositorio

```
trazabilidad-esferas-tlalpujahua/
├── README.md                    ← este archivo
├── main.py                      ← archivo ejecutable: corre todo el proyecto
├── requirements.txt             ← requisitos (solo biblioteca estándar)
├── data/                        ← fuentes de datos (13 archivos CSV, UTF-8)
├── docs/
│   ├── documento_teorico.md     ← documento teórico (fuente)
│   └── documento_teorico.pdf    ← documento teórico (PDF)
├── src/trazabilidad/            ← código fuente del proyecto
│   ├── conexion.py              ← conexión SQLite y verificación de versión
│   ├── esquema.py               ← sección 1: las 12 tablas con sus restricciones
│   ├── carga.py                 ← sección 2: carga de los CSV
│   ├── consultas.py             ← sección 3: las 15 consultas
│   ├── transaccion.py           ← sección 4: transacción con control de errores
│   ├── optimizacion.py          ← sección 5: índices, particiones y vistas
│   ├── pruebas_transaccion.py   ← sección 6: pruebas ANTES/DESPUÉS
│   └── reporte.py               ← impresión de tablas en la terminal
├── tests/test_trazabilidad.py   ← 11 pruebas automáticas
└── salida/                      ← aquí se generan la base .db y resultados.txt
```

## Requisitos del entorno

| Componente | Versión | Nota |
|---|---|---|
| Python | 3.10 o superior | Probado con Python 3.12.3 |
| SQLite | 3.25 o superior | Viene incluido dentro de Python; el programa verifica la versión al iniciar |
| Librerías externas | ninguna | Solo se usan `sqlite3`, `csv`, `argparse`, `dataclasses`, `pathlib` y `unittest` |
| Sistema operativo | Windows, macOS o Linux | |
| Git | cualquiera | Solo para clonar el repositorio |
| Pandoc + XeLaTeX | opcional | Solo si se quiere regenerar el PDF del documento teórico |

No se necesita instalar MySQL ni ningún servidor: SQLite guarda toda la base en un archivo.

## Instrucciones de ejecución paso a paso

**1. Verificar Python.** Abra una terminal (en Windows: PowerShell o CMD) y escriba:

```bash
python --version
```

Debe mostrar `Python 3.10` o mayor. En macOS/Linux puede que el comando sea `python3`. Si no tiene Python, descárguelo de <https://www.python.org/downloads/> y, en Windows, marque la casilla **"Add Python to PATH"** al instalar.

**2. Descargar el repositorio.**

```bash
git clone https://github.com/<su-usuario>/trazabilidad-esferas-tlalpujahua.git
cd trazabilidad-esferas-tlalpujahua
```

Sin Git: en GitHub use *Code → Download ZIP*, descomprima y entre a la carpeta con `cd`.

**3. (Opcional) Crear un entorno virtual.** No es obligatorio porque no hay dependencias, pero es buena práctica:

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate
```

**4. Ejecutar el proyecto.**

```bash
python main.py
```

El programa crea la base, carga los datos, corre las 15 consultas, las pruebas de índices, particiones y vistas, y las 5 pruebas de la transacción. Todo se imprime en la terminal y se guarda también en `salida/resultados.txt`. La base queda en `salida/trazabilidad_tlalpujahua.db` y se puede abrir con [DB Browser for SQLite](https://sqlitebrowser.org/).

Opciones:

```bash
python main.py --memoria       # base temporal en memoria (no crea el .db)
python main.py --sin-reporte   # no escribe salida/resultados.txt
python main.py --bd otra.db    # guarda la base en otra ruta
```

Cada ejecución borra y vuelve a crear la base, así que el resultado siempre es el mismo.

**5. Verificar el resultado.** Al final debe aparecer esta tabla, con las 5 pruebas en `CORRECTO`:

```
| prueba   | resultado_esperado | resultado_obtenido | estado_sin_cambios | veredicto |
| PRUEBA 1 | COMMIT             | COMMIT             | No                 | CORRECTO  |
| PRUEBA 2 | ROLLBACK           | ROLLBACK           | Sí                 | CORRECTO  |
| PRUEBA 3 | ROLLBACK           | ROLLBACK           | Sí                 | CORRECTO  |
| PRUEBA 4 | ROLLBACK           | ROLLBACK           | Sí                 | CORRECTO  |
| PRUEBA 5 | COMMIT             | COMMIT             | No                 | CORRECTO  |
```

El programa termina con código de salida `0` si todo salió como se esperaba y `1` si alguna prueba falló.

**6. Correr las pruebas automáticas.**

```bash
python -m unittest discover -s tests -v
```

Deben pasar las 11 pruebas (`OK`).

**7. (Opcional) Regenerar el PDF del documento teórico.**

```bash
cd docs
pandoc documento_teorico.md -o documento_teorico.pdf --pdf-engine=xelatex
```

## Qué hace cada sección

| Sección | Qué se demuestra | Archivo |
|---|---|---|
| 1. Diseño físico | 12 tablas con llaves primarias, foráneas, `UNIQUE` y `CHECK` (incluida la regla de balance *entrada = aprobadas + merma + retrabajo*) | `esquema.py` |
| 2. Carga | Inserción de los CSV en orden de dependencias, en una sola transacción | `carga.py` |
| 3. Consultas | 15 consultas: JOIN, LEFT JOIN, agregados, `HAVING`, subconsultas, `NOT EXISTS`, CTE y funciones de ventana | `consultas.py` |
| 4. Transacción | Registrar inspección + descontar insumo + cerrar lote como una sola unidad (`BEGIN IMMEDIATE` / `COMMIT` / `ROLLBACK`) | `transaccion.py` |
| 5. Optimización | Índices con plan de ejecución antes/después, particionamiento por año con poda de particiones, y 2 vistas | `optimizacion.py` |
| 6. Pruebas | 1 caso exitoso, 3 errores (stock, `CHECK`, `UNIQUE`) y el cierre automático del lote | `pruebas_transaccion.py` |

## Diferencias respecto a la versión MySQL

SQLite no tiene `ENUM`, procedimientos almacenados ni `PARTITION BY`. Se resolvió así: los `ENUM` son `CHECK (columna IN (...))`; el procedimiento `sp_registrar_inspeccion_con_insumo` es la función `registrar_inspeccion_con_insumo()` en Python con el mismo comportamiento y los mismos mensajes; el bloqueo `SELECT ... FOR UPDATE` se reemplaza por `BEGIN IMMEDIATE`; y el particionamiento se implementa con una tabla física por año, un `CHECK` que protege el rango de cada una y una vista `UNION ALL`. Las fechas de `lote_insumo_uso` se fijaron en el CSV para que los resultados sean idénticos en cada ejecución. La tabla de equivalencias completa está en el documento teórico.

## Fuentes de datos

Los archivos de `data/` son datos de ejemplo construidos para el proyecto (no provienen de un taller real): un CSV por tabla, con encabezado en la primera fila, separados por comas y codificados en UTF-8. `historico_inspecciones_previo.csv` contiene dos registros de 2024 y 2025 que sirven para demostrar el particionamiento.

## Solución de problemas

| Mensaje | Causa y solución |
|---|---|
| `'python' no se reconoce como un comando` | Python no está en el PATH. Reinstálelo marcando *Add Python to PATH*, o use `py main.py` en Windows. |
| `SyntaxError` en una línea con `\|` | Python anterior a 3.10. Instale una versión más reciente. |
| `Se requiere SQLite 3.25 o superior` | Python muy antiguo; actualícelo. |
| `PermissionError` al borrar el `.db` | El archivo está abierto en DB Browser. Ciérrelo y vuelva a ejecutar. |
