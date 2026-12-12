---
title: "Sistema de trazabilidad de producción de esferas navideñas en Tlalpujahua, Michoacán"
subtitle: "Documento teórico: justificación, objetivos, fundamento y metodología"
author: "Nombre del estudiante"
date: "Diciembre de 2026"
lang: es
geometry: margin=2.5cm
fontsize: 11pt
mainfont: DejaVu Serif
monofont: DejaVu Sans Mono
linestretch: 1.2
toc: true
numbersections: true
colorlinks: true
header-includes:
  - \usepackage{amsmath}
  - \usepackage{booktabs}
---

\newpage

# Resumen

Este documento fundamenta el diseño e implementación de una base de datos relacional para la trazabilidad de la producción artesanal de esferas navideñas de vidrio soplado en Tlalpujahua, Michoacán. El sistema registra cada lote de producción a lo largo de seis etapas (soplado, plateado, pintado, decorado, corte y casquillo, y empaque), vincula los lotes de insumo consumidos con los lotes producidos y éstos con los clientes que los recibieron, y calcula indicadores de calidad como la tasa de merma por etapa, el rendimiento de primera calidad (FPY) y la pérdida económica estimada. La implementación original en MySQL se tradujo a Python con SQLite para obtener un proyecto portátil y reproducible que no requiere servidor ni dependencias externas. Se justifica el *porqué* (problemática del sector), el *para qué* (objetivos e impacto) y el *cómo* (modelo relacional, restricciones de integridad, indicadores estadísticos de calidad, teoría de transacciones ACID y técnicas de optimización), y se describe la metodología paso a paso junto con los resultados obtenidos.

**Palabras clave:** trazabilidad, modelo relacional, integridad referencial, transacciones ACID, control estadístico de calidad, índices, particionamiento.

# Introducción y contexto

Tlalpujahua es uno de los Pueblos Mágicos de Michoacán y uno de los centros productores de esferas navideñas más importantes de México. La producción se concentra en talleres familiares y medianos donde cada esfera pasa por un proceso manual: el vidrio se sopla a partir de un tubo calentado, se platea por dentro con una solución de nitrato de plata, se pinta por inmersión, se decora a mano, se le corta la caña y se coloca el casquillo, y finalmente se empaca. La temporada alta se concentra en unos pocos meses, por lo que el volumen de piezas, insumos y pedidos crece en poco tiempo.

En este tipo de talleres el control suele llevarse en libretas o en hojas de cálculo aisladas: una para el inventario de insumos, otra para la producción del día y otra para los pedidos. Esa fragmentación impide responder preguntas que cruzan varias áreas del negocio, por ejemplo: *"Si el lote de nitrato NIT-2026-09 salió defectuoso, ¿qué clientes recibieron esferas plateadas con él?"*

El concepto que resuelve esta necesidad es la **trazabilidad**, definida en la norma ISO 9000:2015 como la capacidad de seguir el historial, la aplicación o la localización de un objeto. En manufactura se distingue entre trazabilidad *hacia atrás* (del producto terminado al origen de sus materias primas) y *hacia adelante* (de una materia prima a todos los productos y clientes donde terminó). El sistema propuesto implementa ambas.

# El porqué: planteamiento del problema

## Problemática

Se identifican cinco problemas concretos en un taller típico:

1. **Merma no cuantificada.** Se sabe que "se rompen piezas", pero no en qué etapa ni en qué proporción. Sin ese dato no es posible priorizar dónde invertir en capacitación o en mejores materiales.
2. **Defectos sin causa raíz.** Un defecto visible al final (por ejemplo, manchas negras en el plateado) puede tener origen en una etapa anterior o en un insumo de mala calidad. Sin registro por etapa y por lote de insumo, el análisis de causa raíz es imposible.
3. **Reclamos sin rastreo.** Cuando un cliente reclama, el taller no puede saber qué otros envíos comparten el mismo origen, lo que impide un retiro preventivo (*recall*) dirigido.
4. **Inventario inconsistente.** Si se registra el uso de un insumo pero se olvida descontarlo, o se descuenta dos veces, el stock en papel deja de coincidir con el físico y se producen faltantes en plena temporada.
5. **Información lenta.** Calcular indicadores a mano consume horas y es propenso a errores aritméticos.

## Justificación

Una base de datos relacional ataca los cinco problemas al mismo tiempo porque (a) centraliza los datos en un solo modelo donde cada hecho se registra una sola vez, (b) hace cumplir reglas de negocio de manera automática mediante restricciones, de modo que un dato inválido no puede entrar, (c) permite cruzar cualquier combinación de entidades con consultas declarativas y (d) garantiza mediante transacciones que las operaciones compuestas se registren completas o no se registren. Se eligió un modelo relacional, y no una hoja de cálculo o una base NoSQL, porque el dominio es fuertemente estructurado y relacional (lotes, etapas, artesanos, insumos y clientes con relaciones bien definidas) y porque la integridad de los datos es el requisito principal.

La traducción a Python con SQLite se justifica por la **reproducibilidad**: cualquier persona puede ejecutar el proyecto con solo tener Python instalado, sin configurar un servidor MySQL, y obtiene exactamente los mismos resultados.

# El para qué: objetivos e impacto

## Objetivo general

Diseñar e implementar una base de datos relacional que registre la trazabilidad completa de la producción de esferas navideñas (del lote de insumo al cliente) y que permita calcular indicadores de calidad confiables para la toma de decisiones del taller.

## Objetivos específicos

1. Modelar el proceso productivo en 12 tablas normalizadas con llaves primarias, foráneas y restricciones de dominio.
2. Expresar como restricción declarativa la ley de conservación de piezas en cada inspección.
3. Formular 15 consultas que respondan preguntas operativas, de calidad, económicas y de trazabilidad.
4. Implementar una transacción atómica que registre la inspección, descuente el insumo y cierre el lote, con manejo de errores y reversión.
5. Aplicar y medir técnicas de optimización: índices, particionamiento por rango y vistas.
6. Verificar el comportamiento del sistema con pruebas reproducibles antes y después de cada operación.

## Impacto esperado

| Dimensión | Impacto |
|---|---|
| Calidad | Identificar la etapa crítica (en los datos de ejemplo, el soplado concentra 13 de 23 piezas perdidas) y actuar sobre ella. |
| Economía | Cuantificar en pesos la pérdida por merma (853.50 MXN en los dos lotes completados) para justificar inversiones. |
| Servicio al cliente | Localizar en segundos los envíos afectados por un insumo defectuoso. |
| Inventario | Evitar faltantes mediante alertas de stock mínimo y descuentos atómicos. |
| Personal | Medir el desempeño por artesano y especialidad con criterios objetivos. |

# El cómo: fundamento teórico

## Modelo relacional

El sistema se basa en el modelo relacional de Codd (1970). Una **relación** $R$ sobre los dominios $D_1, \dots, D_n$ es un subconjunto del producto cartesiano:

$$R \subseteq D_1 \times D_2 \times \cdots \times D_n$$

Cada tabla es una relación, cada fila una tupla y cada columna un atributo con su dominio. Por ejemplo, el dominio del atributo `severidad` es el conjunto finito $\{\text{Menor}, \text{Mayor}, \text{Crítico}\}$, que en el sistema se impone con una restricción `CHECK (severidad IN (...))`.

Las consultas SQL son expresiones del **álgebra relacional**. Las operaciones usadas son la selección $\sigma$, la proyección $\pi$, la reunión natural $\bowtie$, la reunión externa izquierda $\bowtie_{L}$ y la agregación $\gamma$. La consulta 2 (porcentaje de merma por etapa), por ejemplo, equivale a:

$$\gamma_{\text{etapa};\ \sum E,\ \sum M}\left(\text{etapas} \bowtie_{L} \text{inspecciones}\right)$$

La reunión externa izquierda conserva las etapas que aún no tienen inspecciones, de modo que ninguna etapa desaparece del reporte.

## Normalización

Un esquema está en **tercera forma normal (3FN)** si para toda dependencia funcional no trivial $X \rightarrow A$ se cumple que $X$ es superllave o $A$ es parte de una llave candidata. Esto elimina las redundancias que causan anomalías de inserción, actualización y borrado.

En el diseño, el precio de un modelo depende solo del modelo ($\text{id\_modelo} \rightarrow \text{precio\_unitario}$), por lo que vive en `modelos_esfera` y no se repite en cada lote. La relación muchos a muchos entre lotes de producción y lotes de insumo se resuelve con la tabla intermedia `lote_insumo_uso`, cuya existencia es precisamente lo que habilita la trazabilidad hacia adelante. La tabla `detalle_defectos` separa el desglose de defectos de la inspección, porque una inspección puede registrar varios tipos de defecto (relación 1:N).

## Restricciones de integridad

El sistema aplica cuatro tipos de integridad:

* **De entidad:** toda tabla tiene una llave primaria única y no nula.
* **Referencial:** cada llave foránea apunta a una fila existente. Se usa `ON DELETE RESTRICT` para proteger el historial (no se puede borrar un modelo que tiene lotes) y `ON DELETE CASCADE` solo donde el hijo carece de sentido sin el padre (los detalles de una inspección borrada).
* **De dominio:** tipos, `NOT NULL`, listas de valores permitidos y rangos (diámetro entre 0 y 30 cm, orden de etapa entre 1 y 6).
* **Semántica (reglas de negocio):** restricciones que expresan leyes del proceso.

La regla semántica central es la **ecuación de conservación de piezas**. Para cada inspección $i$ con entrada $E_i$, aprobadas $A_i$, merma $M_i$ y retrabajo $R_i$:

$$E_i = A_i + M_i + R_i, \qquad E_i, A_i, M_i, R_i \in \mathbb{Z}_{\geq 0}$$

Es una ley de balance de materia: ninguna pieza puede aparecer ni desaparecer sin quedar registrada en alguna de las tres salidas. Al declararla como `CHECK chk_balance_piezas`, el motor rechaza cualquier registro que la viole, sin depender de que el usuario sume correctamente. La regla complementaria `UNIQUE (id_lote, id_etapa)` garantiza que un lote se inspeccione una sola vez por etapa, de modo que las sumas por lote no se dupliquen.

## Indicadores estadísticos de calidad

Sea $\mathcal{I}_k$ el conjunto de inspecciones de la etapa $k$. Los indicadores se definen como sigue.

**Tasa de merma por etapa** (consultas 2 y vista `vw_kpi_merma_etapa`). Es un estimador de razón de la probabilidad de que una pieza que entra a la etapa $k$ se descarte:

$$\hat{p}_k = \frac{\sum_{i \in \mathcal{I}_k} M_i}{\sum_{i \in \mathcal{I}_k} E_i}$$

Se usa el cociente de sumas, y no el promedio de los cocientes por inspección, porque pondera cada inspección por su tamaño; el promedio simple daría el mismo peso a una inspección de 10 piezas que a una de 100. Si se modela cada pieza como un ensayo de Bernoulli independiente con probabilidad $p_k$ de descarte, $\hat{p}_k$ es el estimador de máxima verosimilitud y su error estándar aproximado es $\sqrt{\hat{p}_k(1-\hat{p}_k)/n_k}$, con $n_k = \sum E_i$. Para el soplado, $\hat{p}_1 = 13/180 = 7.22\,\%$ con error estándar de $1.93$ puntos porcentuales, lo que indica que con tan pocos lotes la estimación todavía es imprecisa y conviene acumular más historia antes de sacar conclusiones fuertes.

**Rendimiento de primera calidad, FPY** (*First Pass Yield*, consulta 3): proporción de piezas aprobadas sin descarte ni retrabajo,

$$\text{FPY} = \frac{\sum A_i}{\sum E_i}.$$

**Rendimiento acumulado, RTY** (*Rolled Throughput Yield*). Para un lote que recorre $K$ etapas con rendimientos $y_k = A_k / E_k$, la probabilidad de que una pieza pase todas las etapas a la primera es el producto

$$\text{RTY} = \prod_{k=1}^{K} y_k .$$

Para el lote 261101-E08-JM-L01, $\text{RTY} = 0.95 \cdot 0.947 \cdot 0.978 \cdot 0.989 \cdot 0.978 \cdot 1 \approx 85.2\,\%$, mientras que su aprovechamiento final (consulta 15) es $89/100 = 89\,\%$. La diferencia de casi 4 puntos es exactamente el valor del retrabajo: piezas que fallaron a la primera pero se recuperaron.

**Análisis de Pareto** (consulta 4). El principio de Pareto, aplicado a la calidad por Juran, sostiene que una minoría de causas explica la mayoría de los defectos. Al ordenar los defectos por piezas afectadas, el porcentaje acumulado del defecto $j$ es $\sum_{l \le j} d_l / \sum_l d_l$. En los datos, *vidrio demasiado delgado* explica el $50\,\%$ de las piezas afectadas y, junto con *manchas negras de plata*, el $84.6\,\%$: dos de cuatro defectos concentran casi todo el problema.

**Pérdida económica** (consulta 7). Para un modelo $m$ con precio $P_m$,

$$L_m = P_m \sum_{i \in \mathcal{I}(m)} M_i .$$

Es una cota inferior de la pérdida real, ya que no incluye el costo del insumo ni de la mano de obra invertida en la pieza descartada.

**Aprovechamiento del lote** (consulta 15): $\left(Q_0 - \sum M_i\right)/Q_0$, donde $Q_0$ es la cantidad inicial.

**Comparación contra la media** (consulta 8). Se seleccionan los lotes con duración $t_j > \bar{t}$, donde $\bar{t} = \frac{1}{n}\sum t_j$ se calcula con una subconsulta.

**Suma acumulada** (consulta 10). La función de ventana calcula $S_j = \sum_{l \le j} Q_l$ ordenando por fecha, lo que describe la curva de producción acumulada.

**Ranking denso** (consulta 5). `DENSE_RANK` asigna posiciones consecutivas sin saltos en caso de empate, de modo que dos artesanos con la misma tasa comparten lugar y el siguiente ocupa el lugar inmediato.

## Transacciones y propiedades ACID

Una **transacción** es una secuencia de operaciones que se trata como una unidad lógica indivisible. Debe cumplir las propiedades ACID (Gray y Reuter, 1993):

* **Atomicidad:** se ejecutan todas las operaciones o ninguna.
* **Consistencia:** lleva la base de un estado válido a otro estado válido.
* **Aislamiento:** las transacciones concurrentes no ven estados intermedios entre sí.
* **Durabilidad:** una vez confirmada, el cambio sobrevive a fallas.

Registrar una inspección involucra cuatro escrituras: insertar la inspección, insertar el consumo, descontar el inventario y, si es la última etapa, cerrar el lote. Formalmente, si $S$ es el estado de la base y $T = \langle w_1, w_2, w_3, w_4 \rangle$ las escrituras, la atomicidad exige

$$T(S) = \begin{cases} w_4(w_3(w_2(w_1(S)))) & \text{si ningún } w_j \text{ falla (COMMIT)} \\ S & \text{si algún } w_j \text{ falla (ROLLBACK)} \end{cases}$$

Sin transacción, una falla en $w_1$ después de haber ejecutado $w_3$ dejaría inventario descontado sin inspección que lo justifique. La prueba 4 del sistema verifica exactamente esto: al repetir una inspección, el `UNIQUE` falla, y el stock de vidrio se mantiene en 37.50 en lugar de bajar a 35.00.

**Control de concurrencia.** Si dos usuarios descuentan el mismo lote de insumo al mismo tiempo, ambos podrían leer un stock de 4 litros, ambos validar que alcanza para 3 y ambos descontar, dejando $-2$ (anomalía de *actualización perdida*). Se evita con **bloqueo pesimista**: en MySQL, `SELECT ... FOR UPDATE` bloquea la fila; en SQLite, `BEGIN IMMEDIATE` adquiere el candado de escritura de la base al iniciar la transacción, de modo que una segunda escritura espera a que la primera termine. Con ello el plan de ejecución es **serializable**: equivale a ejecutar las transacciones una después de otra. La restricción `CHECK (cantidad_disponible >= 0)` actúa como segunda línea de defensa.

## Optimización del rendimiento

**Índices.** Sin índice, localizar las filas con `id_etapa = 1` exige recorrer las $n$ filas de la tabla, con costo $O(n)$. Un índice B-tree mantiene las claves ordenadas en un árbol balanceado de altura $\lceil \log_b n \rceil$, donde $b$ es el factor de ramificación (cientos en la práctica), con lo que la búsqueda cuesta $O(\log_b n + k)$, siendo $k$ el número de filas devueltas. Con $n = 10^6$ y $b = 100$, se pasa de un millón de lecturas a unas tres más las filas resultantes.

Los índices son **compuestos** porque las consultas filtran por dos columnas a la vez. Un índice sobre $(a, b)$ ordena primero por $a$ y, dentro de cada valor de $a$, por $b$; por la regla del prefijo izquierdo sirve para filtros sobre $a$ o sobre $(a, b)$, pero no sobre $b$ sola. Por eso se definió `idx_insp_etapa_fecha (id_etapa, fecha_inspeccion)`: la igualdad va primero y el rango después. El costo de un índice es espacio adicional y escrituras más lentas, por lo que solo se crearon sobre columnas usadas en filtros y agrupaciones frecuentes. El efecto se verifica con el plan de ejecución, que pasa de `SCAN` (recorrido completo) a `SEARCH ... USING INDEX idx_insp_etapa_fecha (id_etapa=? AND fecha_inspeccion>?)`.

**Particionamiento por rango.** Se define una función de partición $f$ que asigna cada fila a una partición según el año de su fecha:

$$f(\text{fecha}) = \begin{cases} p_{2024} & \text{año} < 2025 \\ p_{2025} & 2025 \le \text{año} < 2026 \\ p_{2026} & 2026 \le \text{año} < 2027 \\ p_{\text{futuro}} & \text{año} \ge 2027 \end{cases}$$

Las particiones forman una partición matemática del conjunto de fechas: son disjuntas y su unión lo cubre todo, de modo que cada fila cae en exactamente una. Una consulta sobre el intervalo $[d_1, d_2]$ solo necesita leer las particiones cuyo rango se intersecta con él (**poda de particiones**), y los datos antiguos pueden archivarse eliminando una partición completa en lugar de borrar fila por fila. SQLite no tiene particionamiento nativo, así que se implementó el mismo modelo: una tabla física por partición, un `CHECK` que impide que una fila quede en la partición equivocada, una vista `UNION ALL` que las presenta como una sola tabla y un enrutador en Python que aplica $f$ al insertar y la poda al consultar.

**Vistas.** Una vista es una relación virtual definida por una expresión del álgebra relacional que se evalúa al consultarla. No acelera la consulta por sí misma, pero encapsula lógica compleja (reuniones y cálculos de indicadores) detrás de un nombre, evita duplicar código y ofrece una interfaz estable aunque cambien las tablas subyacentes.

# Metodología paso a paso

El proyecto se desarrolló y se ejecuta siguiendo estas fases:

1. **Análisis del proceso.** Se identificaron las seis etapas del proceso artesanal, los puntos de control de calidad de cada una, los defectos típicos y su etapa de origen, y los flujos de insumos y de envíos.
2. **Modelado conceptual.** Se definieron las entidades (modelo, artesano, etapa, defecto, insumo, lote de insumo, lote de producción, inspección, cliente y envío) y sus relaciones, incluida la relación muchos a muchos entre lotes de producción e insumos.
3. **Modelado lógico y normalización.** Se tradujo el modelo a 12 relaciones en 3FN y se identificaron llaves primarias, foráneas y candidatas (`codigo_modelo`, `codigo_lote`, etcétera).
4. **Diseño físico** (`esquema.py`). Se eligieron tipos de datos y se declararon las restricciones de dominio, referenciales y semánticas, incluida la ecuación de conservación.
5. **Carga de datos** (`carga.py`). Los datos de ejemplo se leen de archivos CSV y se insertan respetando el orden topológico de las dependencias (catálogos antes que tablas dependientes) en una sola transacción, con consultas parametrizadas que previenen la inyección SQL.
6. **Consultas analíticas** (`consultas.py`). Se formularon 15 consultas que cubren trazabilidad, calidad, economía, inventario y desempeño, usando reuniones internas y externas, agregaciones, `HAVING`, subconsultas correlacionadas, `NOT EXISTS`, CTE y funciones de ventana.
7. **Transacción** (`transaccion.py`). Se implementó la función de registro con bloqueo pesimista, validación de stock, manejo de excepciones y reversión.
8. **Optimización** (`optimizacion.py`). Se midió el plan de ejecución antes y después de crear los índices, se construyó la tabla histórica particionada y se crearon las vistas.
9. **Verificación** (`pruebas_transaccion.py` y `tests/`). Se diseñaron cinco escenarios (un éxito, tres errores de distinta naturaleza y un cierre de lote) comparando el estado antes y después, y 11 pruebas unitarias automáticas.

## Equivalencias entre MySQL y SQLite

| MySQL (original) | SQLite / Python (esta versión) |
|---|---|
| `INT AUTO_INCREMENT` | `INTEGER PRIMARY KEY AUTOINCREMENT` |
| `ENUM('a','b')` | `TEXT CHECK (col IN ('a','b'))` |
| `BOOLEAN` | `INTEGER CHECK (col IN (0,1))` |
| `SMALLINT UNSIGNED` | `INTEGER CHECK (col >= 0)` |
| `DECIMAL(10,2)` | `REAL` con `ROUND(..., 2)` |
| `CONCAT(a, ' ', b)` | Operador de concatenación: a &#124;&#124; ' ' &#124;&#124; b |
| `TIMESTAMPDIFF(HOUR, a, b)` | `CAST((julianday(b) - julianday(a)) * 24 AS INTEGER)` |
| `NOW()` | `datetime('now', 'localtime')` |
| Procedimiento almacenado | Función de Python |
| `DECLARE EXIT HANDLER` | `try / except sqlite3.Error` + `ROLLBACK` |
| `SELECT ... FOR UPDATE` | `BEGIN IMMEDIATE` |
| `PARTITION BY RANGE` | Tablas por año + `CHECK` + vista `UNION ALL` + enrutador |
| `SHOW INDEX` / `EXPLAIN` | `PRAGMA index_list` / `EXPLAIN QUERY PLAN` |

Un detalle técnico relevante: en SQLite la división entre enteros es entera ($13/180 = 0$), por lo que todos los porcentajes se calculan como $100.0 \cdot a / b$ para forzar aritmética de punto flotante.

# Resultados

Los resultados completos se generan en `salida/resultados.txt`. Los principales son:

* **Etapa crítica:** soplado, con $7.22\,\%$ de merma, seguida de plateado con $4.19\,\%$. Ambas concentran 20 de las 23 piezas perdidas.
* **FPY por modelo:** $97.32\,\%$ para la esfera roja de 8 cm y $92.11\,\%$ para la dorada de 10 cm.
* **Pérdida estimada:** 540.00 MXN en la esfera dorada y 313.50 MXN en la roja.
* **Trazabilidad:** el lote de nitrato NIT-2026-09 se usó en dos lotes que llegaron a la Galería Navideña CDMX y a Artesanías Morelia; este último registró reclamo.
* **Inventario:** el nitrato de plata está 1 litro por debajo de su stock mínimo.
* **Índices:** el plan pasó de recorrer la tabla a buscar con `idx_insp_etapa_fecha`.
* **Particiones:** las 10 filas históricas quedaron distribuidas 1, 1, 8 y 0, y la consulta de 2026 leyó solo `p2026`.

Pruebas de la transacción:

| Prueba | Escenario | Esperado | Obtenido | Estado tras la prueba |
|---|---|---|---|---|
| 1 | Inspección válida con 2.50 cajas de vidrio | COMMIT | COMMIT | Vidrio 40.00 → 37.50 |
| 2 | 10 L de nitrato con 4 L disponibles | ROLLBACK | ROLLBACK | Sin cambios |
| 3 | $100 + 4 + 0 \ne 114$ (viola el balance) | ROLLBACK | ROLLBACK | Sin cambios |
| 4 | Etapa repetida (viola `UNIQUE`) | ROLLBACK | ROLLBACK | Vidrio sigue en 37.50 |
| 5 | Inspección de empaque | COMMIT | COMMIT | Lote 3 completado y cerrado |

# Limitaciones y trabajo futuro

Los datos son de ejemplo y pocos, por lo que los indicadores ilustran el método pero no describen a un taller real; con más historia podrían construirse cartas de control $p$ por etapa, con límites $\hat{p} \pm 3\sqrt{\hat{p}(1-\hat{p})/n}$, para distinguir variación común de causas especiales. SQLite admite un solo escritor a la vez, lo que basta para un taller pero no para muchos usuarios simultáneos; en ese caso convendría volver a un servidor como MySQL o PostgreSQL, que conservaría el mismo modelo. Como extensiones se proponen una interfaz de captura para los artesanos, códigos QR en la tarjeta viajera de cada lote y un tablero de indicadores.

# Conclusiones

El sistema demuestra que un modelo relacional bien normalizado, con restricciones que traducen las leyes del proceso (como la conservación de piezas), convierte datos dispersos en información para decidir: dónde se pierde producción, cuánto cuesta y a quién afecta. Las transacciones ACID garantizan que el inventario permanezca consistente aun ante errores, y las técnicas de optimización preparan la base para crecer. La versión en Python y SQLite conserva todo el comportamiento del original en MySQL y puede reproducirse en cualquier computadora con un solo comando.

# Referencias

* Codd, E. F. (1970). A relational model of data for large shared data banks. *Communications of the ACM, 13*(6), 377–387.
* Elmasri, R., y Navathe, S. B. (2016). *Fundamentals of Database Systems* (7.ª ed.). Pearson.
* Gray, J., y Reuter, A. (1993). *Transaction Processing: Concepts and Techniques*. Morgan Kaufmann.
* International Organization for Standardization. (2015). *ISO 9000:2015. Sistemas de gestión de la calidad: Fundamentos y vocabulario*.
* Juran, J. M., y Godfrey, A. B. (1999). *Juran's Quality Handbook* (5.ª ed.). McGraw-Hill.
* Montgomery, D. C. (2019). *Introduction to Statistical Quality Control* (8.ª ed.). Wiley.
* Silberschatz, A., Korth, H. F., y Sudarshan, S. (2020). *Database System Concepts* (7.ª ed.). McGraw-Hill.
* SQLite Consortium. (2024). *SQLite Documentation: Query Planning; Transactions; CREATE INDEX*. https://www.sqlite.org/docs.html
* Python Software Foundation. (2024). *sqlite3 — DB-API 2.0 interface for SQLite databases*. https://docs.python.org/3/library/sqlite3.html
