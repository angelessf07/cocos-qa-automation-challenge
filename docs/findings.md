# Reporte de hallazgos — Cocos Challenge QA Automation

## Contexto

**SUT:** `https://dummy-api-topaz.vercel.app`

**Fuente de referencia:** challenge + comportamiento esperado con `X-Enable-Bugs: off` (golden path).

**Método de validación:** exploración HTTP directa y ejecución de la suite automatizada con `pytest` utilizando los niveles:

* `off`
* `easy`
* `medium`
* `hard`

Según la consigna, `X-Enable-Bugs: off` representa el comportamiento correcto de la API y se utiliza como línea base para las aserciones.

Los niveles `easy`, `medium` y `hard` introducen defectos intencionales de dificultad creciente.

Este reporte agrupa los fallos por **comportamiento raíz**. Un mismo defecto puede provocar la falla de múltiples tests automatizados, por lo que la cantidad de tests fallidos no representa necesariamente la cantidad de defectos independientes.

---

# Resumen

## Defectos confirmados

| ID     | Severidad | Hallazgo                                                                               | Nivel                      |
| ------ | --------- | -------------------------------------------------------------------------------------- | -------------------------- |
| BUG-01 | Crítica   | SELL sin tenencias se ejecuta y acredita efectivo                                      | easy / medium / hard       |
| BUG-02 | Crítica   | Es posible vender acciones reservadas por una LIMIT SELL PENDING                       | easy                       |
| BUG-03 | Alta      | El precio utilizado para ejecutar una MARKET no coincide con el `last_price` publicado | easy / medium / hard       |
| BUG-04 | Alta      | LIMIT BUY PENDING no reserva efectivo                                                  | easy / hard                |
| BUG-05 | Alta      | MARKET se ejecuta utilizando `close_price` en lugar de `last_price`                    | hard                       |
| BUG-06 | Alta      | Una orden MARKET puede crearse en estado `PENDING`                                     | hard                       |
| BUG-07 | Media     | `quantity` fraccionaria es aceptada y truncada silenciosamente                         | medium / hard              |
| BUG-08 | Baja      | `quantity` de tipo string es aceptada mediante coerción                                | off / easy / medium / hard |

## Inconsistencias respecto del golden path

| ID     | Severidad | Hallazgo                                                 | Nivel                |
| ------ | --------- | -------------------------------------------------------- | -------------------- |
| OBS-01 | Baja      | `POST /orders` responde `200` en lugar de `201`          | medium / hard        |
| OBS-02 | Baja      | `/search` cambia su sensibilidad a mayúsculas/minúsculas | easy / medium / hard |

## Ambigüedades / comportamientos no especificados

| ID     | Hallazgo                                                                |
| ------ | ----------------------------------------------------------------------- |
| OBS-03 | `/search` sin `query` o con `query` vacío devuelve el catálogo completo |

---

# Resultados de la suite

| `X-Enable-Bugs` | Passed | Failed | Interpretación                                                  |
| --------------- | -----: | -----: | --------------------------------------------------------------- |
| `off`           |     52 |      0 | Golden path de la suite                                         |
| `easy`          |     49 |      3 | Se detectan desviaciones de reglas de negocio                   |
| `medium`        |     33 |     19 | Se agregan defectos y fallos derivados del cambio `201 → 200`   |
| `hard`          |     33 |     19 | Se agregan desviaciones en ejecución y estado de órdenes MARKET |

> **Nota:** la cantidad de tests fallidos no equivale a la cantidad de defectos independientes. Por ejemplo, el cambio de HTTP `201` a `200` provoca fallos secundarios en escenarios de reset, aislamiento y creación de órdenes, aunque el estado subyacente sea correcto.

---

# Defectos confirmados

## BUG-01 — SELL sin tenencias se ejecuta y acredita efectivo

| Campo         | Detalle                                     |
| ------------- | ------------------------------------------- |
| **Severidad** | Crítica                                     |
| **Niveles**   | `easy`, `medium`, `hard`                    |
| **Área**      | Órdenes / Portfolio / Integridad financiera |

### Regla afectada

Una orden de venta debe reservar acciones disponibles.

Una cuenta recién reiniciada comienza sin posiciones, por lo que no existen acciones disponibles para vender.

### Precondiciones

* Utilizar un `X-Candidate-Id` aislado.
* Ejecutar `POST /reset`.
* La cuenta queda con `1.000.000 ARS` y sin holdings.

### Pasos para reproducir

1. Configurar `X-Enable-Bugs: easy`.
2. Ejecutar `POST /reset`.
3. Crear una orden:

```json
{
  "instrument_id": 1,
  "side": "SELL",
  "type": "MARKET",
  "quantity": 2
}
```

4. Consultar `GET /portfolio`.

### Resultado esperado

La orden debe rechazarse porque no existen acciones disponibles para reservar.

En el golden path (`off`), la API responde:

```text
400
{"error":"Insufficient shares"}
```

El portfolio debe permanecer:

```text
cash: 1000000
holdings: []
```

### Resultado obtenido

En `easy`:

```text
201
status: FILLED
price: 45.72
```

Portfolio:

```text
cash: 1000091.44
holdings: []
```

En `medium` ocurre el mismo comportamiento con HTTP `200`.

En `hard`, además, la ejecución utiliza `close_price` (`50.07`).

### Impacto

La API permite generar efectivo mediante la venta de activos inexistentes.

El efectivo acreditado puede utilizarse posteriormente para realizar nuevas compras, afectando directamente la integridad financiera de la cuenta.

### Evidencia

```text
POST /orders
{"status":"FILLED","price":45.72,"quantity":2,...}

GET /portfolio
{"cash":1000091.44,"holdings":[]}
```

**Test asociado:** `test_sell_without_holdings_is_rejected`

---

## BUG-02 — Es posible vender acciones reservadas por una LIMIT SELL PENDING

| Campo                 | Detalle                                    |
| --------------------- | ------------------------------------------ |
| **Severidad**         | Crítica                                    |
| **Nivel reproducido** | `easy`                                     |
| **Área**              | Órdenes / Reservas / Integridad financiera |

### Regla afectada

Una orden SELL reserva acciones.

Mientras una orden permanece `PENDING`, la reserva debe reducir la cantidad disponible para nuevas órdenes.

### Pasos para reproducir

1. Ejecutar `POST /reset`.
2. Realizar MARKET BUY de `7` DYCA.
3. Crear LIMIT SELL de `4` DYCA con un precio suficientemente alejado para mantener la orden `PENDING`.
4. Verificar `GET /portfolio`.
5. Crear MARKET SELL de `4` DYCA.

### Resultado esperado

Después de reservar 4 de las 7 acciones:

```text
available quantity: 3
```

Una nueva venta de 4 acciones debe rechazarse por no existir cantidad suficiente disponible.

### Resultado obtenido

La LIMIT queda:

```text
201 PENDING
```

El portfolio refleja:

```text
quantity: 3
```

Sin embargo, la nueva MARKET SELL de 4:

```text
201 FILLED
price: 45.72
```

El efectivo aumenta, pero el holding continúa mostrando:

```text
quantity: 3
```

### Impacto

La reserva es visible en el portfolio pero no es respetada al validar una nueva venta.

Esto permite acreditar efectivo sin consumir las acciones disponibles, generando una inconsistencia en el estado financiero.

### Evidencia

```text
MARKET SELL 4
{"side":"SELL","quantity":4,"status":"FILLED"}
```

Portfolio posterior:

```text
{"cash":999862.84,"holdings":[{"ticker":"DYCA","quantity":3,...}]}
```

**Test asociado:** `test_pending_limit_sell_reserves_shares`

---

## BUG-03 — El precio de ejecución MARKET no coincide con el `last_price` publicado

| Campo         | Detalle                          |
| ------------- | -------------------------------- |
| **Severidad** | Alta                             |
| **Niveles**   | `easy`, `medium`, `hard`         |
| **Área**      | Instrumentos / Pricing / Órdenes |

### Regla afectada

Las órdenes MARKET deben ejecutarse utilizando el `last_price` del instrumento.

### Pasos para reproducir

1. Consultar `GET /instruments` con `X-Enable-Bugs: off`.
2. Identificar MIRG.
3. Repetir la consulta con `X-Enable-Bugs: easy`.
4. Crear una MARKET BUY de MIRG.

### Resultado esperado

El precio utilizado para ejecutar la MARKET debe coincidir con el `last_price` publicado por `/instruments`.

### Resultado obtenido

Con `off`:

```json
{
  "ticker": "MIRG",
  "last_price": 40.88,
  "close_price": 37.74
}
```

Con `easy`:

```json
{
  "ticker": "MIRG",
  "last_price": 0,
  "close_price": 37.74
}
```

Sin embargo, una MARKET BUY se ejecuta a:

```text
price: 40.88
```

y no al `last_price: 0` expuesto por el catálogo.

### Impacto

Dos componentes de la API presentan precios distintos para el mismo instrumento.

El cliente no puede determinar el precio real de ejecución utilizando la información publicada por `/instruments`.

### Evidencia

```text
GET /instruments → MIRG last_price: 0

POST /orders → MARKET BUY MIRG
{"instrument_id":5,"price":40.88,"status":"FILLED"}
```

**Test asociado:** `test_instrument_prices_are_positive`

---

## BUG-04 — LIMIT BUY PENDING no reserva efectivo

| Campo                    | Detalle              |
| ------------------------ | -------------------- |
| **Severidad**            | Alta                 |
| **Niveles reproducidos** | `easy`, `hard`       |
| **Área**                 | Portfolio / Reservas |

### Regla afectada

Una orden BUY debe reservar efectivo.

Mientras una LIMIT permanece `PENDING`, esa reserva debe reducir el efectivo disponible para nuevas órdenes.

### Pasos para reproducir

1. Ejecutar `POST /reset`.
2. Crear LIMIT BUY:

```json
{
  "instrument_id": 1,
  "side": "BUY",
  "type": "LIMIT",
  "quantity": 5,
  "price": 22.86
}
```

3. Verificar mediante `GET /orders` que la orden continúa `PENDING`.
4. Consultar `GET /portfolio`.

### Resultado esperado

Mientras la orden continúe `PENDING`, debe reservar:

```text
5 × 22.86 = 114.30 ARS
```

Por lo tanto:

```text
cash esperado: 999885.70
```

### Resultado obtenido

La orden permanece:

```text
status: PENDING
quantity: 5
price: 22.86
```

pero el portfolio devuelve:

```text
cash: 1000000
holdings: []
```

### Impacto

El efectivo comprometido por una orden pendiente continúa disponible para nuevas operaciones, permitiendo sobreasignar fondos.

### Evidencia

```text
GET /orders
{"type":"LIMIT","status":"PENDING","quantity":5,"price":22.86}

GET /portfolio
{"cash":1000000,"holdings":[]}
```

**Test asociado:** `test_pending_limit_buy_reserves_cash`

> La validación se realiza únicamente mientras la orden continúa efectivamente en estado `PENDING`, debido a que la resolución de órdenes LIMIT es no determinística.

---

## BUG-05 — MARKET se ejecuta a `close_price` en lugar de `last_price`

| Campo         | Detalle           |
| ------------- | ----------------- |
| **Severidad** | Alta              |
| **Nivel**     | `hard`            |
| **Área**      | Órdenes / Pricing |

### Regla afectada

Las órdenes MARKET deben ejecutarse inmediatamente al `last_price` del instrumento.

### Pasos para reproducir

1. Consultar DYCA.
2. Verificar:

```text
last_price: 45.72
close_price: 50.07
```

3. Ejecutar `POST /reset`.
4. Crear MARKET BUY de 2 DYCA.
5. Consultar `GET /portfolio`.

### Resultado esperado

```text
price: 45.72
cash: 999908.56
avg_cost_price: 45.72
```

### Resultado obtenido

```text
price: 50.07
cash: 999899.86
avg_cost_price: 50.07
```

El holding continúa exponiendo:

```text
last_price: 45.72
```

### Impacto

La orden se ejecuta utilizando un precio diferente del documentado, afectando el efectivo y el costo promedio de la posición.

### Evidencia

```text
POST /orders
price: 50.07

GET /portfolio
cash: 999899.86
avg_cost_price: 50.07
last_price: 45.72
```

**Tests asociados:**

* `test_market_buy_decreases_cash_by_quantity_times_last_price`
* `test_market_buy_creates_holding_at_last_price`

---

## BUG-06 — Una orden MARKET puede crearse en estado `PENDING`

| Campo         | Detalle          |
| ------------- | ---------------- |
| **Severidad** | Alta             |
| **Nivel**     | `hard`           |
| **Área**      | Órdenes / Estado |

### Regla afectada

Las órdenes MARKET deben ejecutarse inmediatamente y quedar en estado `FILLED`.

### Pasos para reproducir

1. Ejecutar `POST /reset`.
2. Crear MARKET BUY de DYCA.
3. Inspeccionar el status devuelto por `POST /orders`.

### Resultado esperado

```text
status: FILLED
```

### Resultado obtenido

En ejecuciones reproducidas, la API devuelve:

```text
status: PENDING
```

aunque el efectivo ya fue debitado y el holding fue creado.

### Impacto

El estado informado por la orden no representa el efecto que la operación ya produjo sobre el portfolio.

Además, introduce un comportamiento no determinístico en un tipo de orden que debería ejecutarse inmediatamente.

### Evidencia

```text
POST /orders
{"type":"MARKET","price":50.07,"status":"PENDING"}

GET /portfolio
{"cash":999899.86,"holdings":[{"quantity":2,...}]}
```

**Test asociado:** `test_market_buy_fills_immediately_at_last_price`

---

## BUG-07 — `quantity` fraccionaria es aceptada y truncada

| Campo         | Detalle               |
| ------------- | --------------------- |
| **Severidad** | Media                 |
| **Niveles**   | `medium`, `hard`      |
| **Área**      | Validación de entrada |

### Regla afectada

No se admiten fracciones de acciones y `quantity` debe ser un entero positivo.

### Pasos para reproducir

Crear MARKET BUY enviando:

```json
{
  "instrument_id": 1,
  "side": "BUY",
  "type": "MARKET",
  "quantity": 1.5
}
```

### Resultado esperado

La orden debe rechazarse porque `1.5` no es un entero positivo.

En `off`, el mismo request responde:

```text
400
{"error":"quantity must be a positive integer"}
```

### Resultado obtenido

```text
200
quantity: 1
status: FILLED
price: 45.72
```

### Impacto

La API acepta un valor inválido y modifica silenciosamente la cantidad solicitada mediante truncamiento en lugar de rechazar el request.

### Evidencia

```text
request quantity: 1.5
response quantity: 1
status: FILLED
```

**Test asociado:** `test_quantity_must_be_a_positive_integer[fractional]`

---

## BUG-08 — `quantity` de tipo string es aceptada mediante coerción

| Campo         | Detalle               |
| ------------- | --------------------- |
| **Severidad** | Baja                  |
| **Niveles**   | Todos, incluido `off` |
| **Área**      | Validación de entrada |

### Regla afectada

`quantity` debe representar un entero positivo.

### Pasos para reproducir

Crear MARKET BUY enviando:

```json
{
  "instrument_id": 1,
  "side": "BUY",
  "type": "MARKET",
  "quantity": "3"
}
```

### Resultado esperado

El request debe rechazarse debido a que `quantity` fue enviado como string y no como valor numérico entero.

### Resultado obtenido

Con `off`:

```text
201
quantity: 3
status: FILLED
```

La API realiza coerción implícita:

```text
"3" → 3
```

### Impacto

La API acepta tipos de datos distintos de los esperados, reduciendo la robustez de la validación de entrada y pudiendo ocultar errores de integración de clientes.

### Evidencia

```text
request: "quantity": "3"
response: "quantity": 3
status: FILLED
```

### Observación

Este comportamiento también ocurre con `X-Enable-Bugs: off`, por lo que no corresponde a uno de los defectos activados exclusivamente mediante los niveles `easy`, `medium` o `hard`.

---

# Inconsistencias respecto del golden path

Los siguientes comportamientos se documentan como inconsistencias debido a que difieren de `X-Enable-Bugs: off`, pero la consigna no define explícitamente el resultado esperado.

## OBS-01 — `POST /orders` cambia de HTTP `201` a `200`

| Campo         | Detalle          |
| ------------- | ---------------- |
| **Severidad** | Baja             |
| **Niveles**   | `medium`, `hard` |
| **Área**      | Contrato HTTP    |

### Comportamiento observado

Golden path:

```text
POST /orders → 201
```

`medium` / `hard`:

```text
POST /orders → 200
```

El body mantiene la estructura de una orden creada correctamente.

### Impacto

La diferencia provoca fallos en consumidores o tests que esperan el mismo contrato HTTP del golden path.

También genera fallos secundarios en tests de reset, aislamiento y creación de órdenes que utilizan `201` como precondición.

### Nota

No se establece explícitamente que `POST /orders` deba responder HTTP `201`. Por este motivo se registra como inconsistencia respecto del golden path y no como incumplimiento directo de una regla documentada.

---

## OBS-02 — `/search` cambia sensibilidad a mayúsculas/minúsculas

| Campo         | Detalle                  |
| ------------- | ------------------------ |
| **Severidad** | Baja                     |
| **Niveles**   | `easy`, `medium`, `hard` |
| **Área**      | Search                   |

### Pasos para reproducir

Comparar:

```text
GET /search?query=DYCA
GET /search?query=dyca
```

### Golden path

Con `off`, ambas búsquedas encuentran el mismo instrumento.

### Resultado con bugs habilitados

```text
DYCA → 1 resultado
dyca → []
```

### Nota

La consigna establece que `/search` busca instrumentos por ticker, pero no define explícitamente si la búsqueda debe ser case-sensitive o case-insensitive.

Por este motivo se registra como una inconsistencia respecto del golden path y no como una violación directa del contrato documentado.

---

# Ambigüedades / comportamientos no especificados

## OBS-03 — `/search` sin `query` devuelve el catálogo completo

### Pasos

Ejecutar:

```text
GET /search
```

o:

```text
GET /search?query=
```

### Resultado obtenido

```text
HTTP 200
```

con los 26 instrumentos.

### Análisis

La documentación presenta el endpoint como:

```text
GET /search?query=<texto>
```

pero no especifica qué comportamiento debe tener la API cuando `query` está ausente o vacío.

Por este motivo no se clasifica como defecto confirmado.

Se documenta como comportamiento ambiguo que debería definirse explícitamente en el contrato.

---

# Comportamientos verificados sin defecto

Durante la exploración también se validaron comportamientos que inicialmente podían parecer fallas pero resultaron consistentes con la documentación o con el estado real del sistema:

* El aislamiento mediante `X-Candidate-Id` funciona en `medium` y `hard`.
* `POST /reset` elimina correctamente el estado asociado al candidato.
* Algunos tests de aislamiento y reset fallan en `medium` / `hard` únicamente porque `POST /orders` responde `200` en lugar del `201` utilizado por la suite como baseline.
* Los IDs de órdenes continúan siendo únicos cuando la creación de la orden se completa correctamente.
* Una LIMIT puede permanecer `PENDING`, pasar a `FILLED` o pasar a `REJECTED`; este comportamiento es no determinístico y está contemplado por la consigna.
* Los campos adicionales presentes en las respuestas no se consideran defectos mientras no contradigan el comportamiento documentado.

---

# Reproducción mediante la suite

```bash
pytest --enable-bugs=off

pytest --enable-bugs=easy

pytest --enable-bugs=medium

pytest --enable-bugs=hard
```

Resultados observados:

```text
off     → 52 passed
easy    → 49 passed, 3 failed
medium  → 33 passed, 19 failed
hard    → 33 passed, 19 failed
```

## Reportes

HTML:

```text
reports/report.html
```

Allure:

```bash
allure serve reports/allure-results
```

---

# Criterio utilizado para clasificar los hallazgos

Se consideró **defecto confirmado** cuando el comportamiento contradice directamente una regla de negocio documentada.

Se consideró **inconsistencia respecto del golden path** cuando el comportamiento cambia al habilitar defectos pero la consigna no define explícitamente esa condición.

Se consideró **ambigüedad / observación** cuando la documentación no permite determinar inequívocamente cuál debería ser el comportamiento esperado.
