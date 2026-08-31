# Plan de Pruebas — Cocos Challenge API

## 1. Objetivo

Validar el comportamiento funcional, contractual y de aislamiento de la API REST provista para el Cocos Challenge.

La estrategia se concentra en las reglas con mayor impacto sobre el sistema: creación de órdenes, actualización del portafolio, manejo del estado por candidato, validación de headers y consistencia de los contratos HTTP.

La suite se ejecuta contra el comportamiento esperado del sistema (`X-Enable-Bugs: off`) y puede reutilizarse contra los niveles de defectos inyectados (`easy`, `medium` y `hard`) para evidenciar desviaciones respecto del golden path.

---

## 2. Alcance

La automatización contempla los siguientes endpoints:

* `GET /instruments`
* `GET /search`
* `GET /portfolio`
* `GET /orders`
* `POST /orders`
* `POST /reset`

La cobertura se divide en:

* pruebas funcionales;
* validación de contratos OpenAPI;
* validaciones transversales de aislamiento de datos.

---

## 3. Estrategia de pruebas

### 3.1 Pruebas funcionales

Se validan reglas de negocio y comportamiento observable de la API.

### 3.2 Pruebas de contrato

Las respuestas exitosas de los endpoints son validadas contra la especificación OpenAPI.

Se cubren:

* catálogo de instrumentos;
* búsqueda;
* portfolio vacío y con holdings;
* historial de órdenes vacío y con órdenes;
* creación de órdenes;
* reset.

### 3.3 Pruebas no funcionales

Se valida el aislamiento del estado utilizando distintos valores de `X-Candidate-Id`, verificando que las operaciones realizadas por un candidato no afecten el portfolio ni las órdenes de otro.

---

## 4. Casos cubiertos

### 4.1 Headers

#### `X-Enable-Bugs`

Se valida que:

* un valor inválido devuelva HTTP `400`;
* la ausencia del header devuelva HTTP `400`;
* los niveles documentados sean aceptados;
* los valores sean tratados de manera case-insensitive.

#### `X-Candidate-Id`

Se valida que:

* `/search` pueda utilizarse sin `X-Candidate-Id`;
* `/portfolio` requiera `X-Candidate-Id`;
* `GET /orders` requiera `X-Candidate-Id`;
* `POST /orders` requiera `X-Candidate-Id`;
* `/reset` requiera `X-Candidate-Id`.

---

## 4.2 Instruments

Se valida que:

* `GET /instruments` responda HTTP `200`;
* el catálogo no esté vacío;
* `last_price` sea positivo;
* `close_price` sea positivo;
* los tickers sean únicos;
* los identificadores de instrumentos sean únicos;
* el conjunto de tickers permanezca consistente entre llamadas consecutivas.

No se asume un orden determinado de los instrumentos en la respuesta.

---

## 4.3 Search

Se valida la búsqueda por ticker.

Los casos cubiertos verifican que:

* una búsqueda por un ticker existente responda HTTP `200`;
* el instrumento buscado se encuentre entre los resultados;
* todos los resultados obtenidos pertenezcan al catálogo de `/instruments`.

No se validan comportamientos de búsqueda por prefijo, coincidencia parcial o case-insensitive cuando estos no forman parte explícita del comportamiento documentado.

---

## 4.4 Orders

### MARKET BUY

Se valida que una orden MARKET de compra:

* responda HTTP `201`;
* quede inmediatamente en estado `FILLED`;
* se ejecute al `last_price` del instrumento;
* mantenga correctamente cantidad, side y tipo de orden.

### MARKET SELL

Luego de generar tenencia suficiente se valida que una orden MARKET de venta:

* responda HTTP `201`;
* quede en estado `FILLED`;
* se ejecute al `last_price`.

### LIMIT

Se valida que una orden LIMIT:

* responda HTTP `201`;
* se cree inicialmente en estado `PENDING`.

No se realiza polling esperando una resolución posterior debido a que la transición de una orden LIMIT puede ser no determinística.

### Historial

Se valida que:

* una orden ejecutada pueda recuperarse posteriormente mediante `GET /orders`;
* conserve su identificador;
* mantenga el `instrument_id`;
* conserve su estado esperado.

### Validaciones negativas

Se verifica el rechazo con HTTP `400` de:

* cantidad `0`;
* cantidad negativa;
* cantidad fraccionaria;
* orden LIMIT sin `price`;
* `side` inválido;
* `type` inválido;
* compra sin cash suficiente;
* venta sin holdings suficientes.

### Identificadores

También se valida que distintas órdenes creadas reciban identificadores únicos y que no existan IDs duplicados en el historial consultado.

---

## 4.5 Portfolio

### Estado inicial

Luego de limpiar la cuenta se verifica:

* cash inicial esperado;
* ausencia de holdings.

### Compra MARKET

Luego de una compra MARKET se valida:

* disminución del cash según `quantity × last_price`;
* creación del holding correspondiente;
* cantidad adquirida;
* `avg_cost_price`;
* `last_price`.

### Compras sucesivas

Se realizan compras repetidas del mismo instrumento para comprobar que:

* exista un único holding para el ticker;
* las cantidades se acumulen correctamente.

### Venta MARKET

Luego de comprar y vender parcialmente se valida:

* incremento correspondiente del cash;
* reducción de la cantidad disponible;
* consistencia del holding restante.

### Reserva de cash en órdenes LIMIT BUY

Después de crear una orden LIMIT BUY se consulta nuevamente la orden y el portfolio.

La validación se adapta al estado observado:

* si continúa `PENDING`, el cash reservado debe quedar descontado;
* si pasa a `REJECTED`, el cash debe restaurarse;
* si pasa a `FILLED`, el portfolio debe reflejar la ejecución.

### Reserva de instrumentos en órdenes LIMIT SELL

Luego de contar con holdings y crear una LIMIT SELL:

* si permanece `PENDING`, las unidades reservadas dejan de estar disponibles para otra venta;
* se verifica que no sea posible vender más unidades de las disponibles;
* si la orden resulta `REJECTED`, las unidades deben volver a quedar disponibles;
* si queda `FILLED`, el holding debe reflejar la cantidad remanente.

---

## 4.6 Reset

Se modifica primero el estado de una cuenta mediante una compra MARKET y luego se ejecuta `/reset`.

Se valida que el reset:

* responda HTTP `200`;
* restaure el cash inicial;
* elimine todos los holdings;
* elimine el historial de órdenes.

---

## 4.7 Aislamiento por candidato

Se utilizan dos clientes con distintos `X-Candidate-Id`.

Luego de generar una orden y modificar el portfolio de un candidato se valida que:

* el segundo candidato mantenga su cash inicial;
* no posea holdings;
* no posea órdenes;
* realizar un reset sobre el segundo candidato no modifique el estado del primero;
* la orden creada por el primer candidato continúe disponible en su propio historial.

---

## 4.8 Contratos OpenAPI

Se valida que las respuestas exitosas correspondan al contrato OpenAPI para:

| Endpoint       | Método | Status validado |
| -------------- | ------ | --------------: |
| `/instruments` | GET    |             200 |
| `/search`      | GET    |             200 |
| `/portfolio`   | GET    |             200 |
| `/orders`      | GET    |             200 |
| `/orders`      | POST   |             201 |
| `/reset`       | POST   |             200 |

También se validan estados no vacíos para portfolio y órdenes, generando previamente una orden MARKET.

---

## 5. Priorización basada en riesgo

La ejecución se prioriza según el impacto potencial sobre el negocio:

1. **Dinero y holdings**

   * actualización de cash;
   * compra y venta;
   * reservas de cash y títulos.

2. **Órdenes**

   * ejecución MARKET;
   * creación LIMIT;
   * validaciones de negocio;
   * historial.

3. **Aislamiento de datos**

   * separación del estado por `X-Candidate-Id`;
   * comportamiento de reset.

4. **Headers y acceso a endpoints**

   * `X-Enable-Bugs`;
   * `X-Candidate-Id`.

5. **Contrato de API**

   * estructura y tipos de respuestas exitosas.

6. **Catálogo y búsqueda**

   * instrumentos disponibles;
   * búsqueda por ticker;
   * consistencia del catálogo.

---

## 6. Datos de prueba

Los datos utilizados se obtienen dinámicamente siempre que sea posible.

Los instrumentos utilizados para crear órdenes se seleccionan a partir de `GET /instruments`, evitando depender de identificadores hardcodeados.

Antes de escenarios que modifican el estado se utiliza `/reset` para obtener una cuenta conocida y reproducible.

Los escenarios que requieren holdings generan previamente las posiciones necesarias mediante órdenes MARKET.

---

## 7. Manejo del estado

Los tests que modifican portfolio u órdenes parten de una cuenta limpia.

`POST /reset` funciona como mecanismo de preparación del escenario y permite reducir dependencias entre tests.

Para las órdenes LIMIT no se espera activamente una transición de estado. Después de la creación se consulta el estado disponible y se valida la consistencia del portfolio según sea:

* `PENDING`;
* `FILLED`;
* `REJECTED`.

Esto evita introducir flakiness derivada de esperar un resultado aleatorio.

---

## 8. Criterios de aprobación

Para considerar válido el golden path:

* todos los tests deben finalizar correctamente con `X-Enable-Bugs: off`;
* las reglas funcionales documentadas deben cumplirse;
* las respuestas exitosas deben ajustarse al contrato OpenAPI;
* los datos de distintos candidatos deben permanecer aislados;
* ningún escenario debe depender del resultado aleatorio de una orden LIMIT.

Al ejecutar la misma suite con defectos habilitados pueden esperarse fallos cuando el comportamiento introducido se aparte de estas reglas.

---

## 9. Fuera de alcance

La suite actual no contempla:

* pruebas de UI / React Native;
* pruebas end-to-end de la aplicación móvil;
* performance, carga o stress;
* validación de SLA o tiempos máximos de respuesta;
* polling hasta la resolución de órdenes LIMIT;
* reproducción explícita de cada defecto de los niveles `easy`, `medium` y `hard`;
* validación exhaustiva de schemas de error cuando no existe contrato documentado para ellos;
* comportamientos de búsqueda no especificados por el contrato.

---

## 10. Evidencias y reportes

La ejecución puede generar:

* reporte HTML de pytest;
* JUnit XML;
* resultados Allure.

Ante fallos, la evidencia debe permitir identificar el escenario, el assertion que falló y la respuesta HTTP asociada, facilitando la relación entre un test fallido y un posible hallazgo.

---

## 11. Riesgos y consideraciones

### Órdenes LIMIT no determinísticas

Su resolución posterior puede variar entre ejecuciones. Para mantener estabilidad, la suite valida el estado inicial y posteriormente la consistencia del portfolio según el estado observado, en lugar de exigir una transición determinada.

### Estado compartido

Portfolio y órdenes son recursos stateful. El uso de cuentas limpias y `X-Candidate-Id` permite reducir interferencias entre escenarios.

### Dependencia del catálogo

Las pruebas de órdenes requieren al menos un instrumento disponible. Los instrumentos se obtienen dinámicamente del endpoint de catálogo para evitar dependencia de datos estáticos.

### Defectos inyectados

Los tests se diseñan contra reglas de negocio y contratos esperados, no específicamente contra la implementación de cada bug conocido. Los defectos deberían manifestarse mediante la ruptura de alguna de esas invariantes.
