# Cocos Challenge — QA Automation (API)

Suite de automatización de la API REST del challenge de Cocos.

## Documentación

* [Plan de pruebas](docs/test-plan.md) — estrategia, alcance, priorización, cobertura y criterios de aprobación.
* [Reporte de hallazgos](docs/findings.md) — defectos e inconsistencias detectados durante la ejecución de la suite.

## Por qué API y no UI

El riesgo de este sistema está en órdenes, dinero y estado por candidato. Esas reglas viven en la API. La app React Native consume ese contrato; automatizar la API cubre el núcleo de negocio con menos flakiness que UI.

## Requisitos

* Python 3.9+
* `pip`
* [Allure Commandline](https://allurereport.org/docs/install/) para ver el reporte gráfico (opcional para correr pytest). Requiere Java 8+.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

`requirements.txt` incluye `allure-pytest`. Editá `.env` y poné un `CANDIDATE_ID` propio. Ese header aísla tu portafolio y tus órdenes del resto de los candidatos.

En Windows, el venv se activa con `.venv\Scripts\activate`.

La CLI de Allure se instala aparte (ver [Reportes → Allure](#allure)). `brew` es solo macOS.

## Cómo ejecutar

```bash
pytest
```

Eso corre la suite contra el golden path (`ENABLE_BUGS=off`).

```bash
pytest --enable-bugs=easy
pytest --enable-bugs=medium
pytest --enable-bugs=hard
```

Los niveles `easy`, `medium` y `hard` introducen desviaciones deliberadas respecto del golden path. Las validaciones de la suite permiten evidenciar esas diferencias mediante tests fallidos.

Correr por tipo:

```bash
pytest -m functional
pytest -m contract
pytest -m non_functional
```

## Reportes

Pytest genera, en cada corrida:

* HTML: `reports/report.html`
* JUnit: `reports/junit.xml`
* Allure (datos): `reports/allure-results`

### Allure

1. Instalar dependencias de Python (incluye `allure-pytest`):

```bash
pip install -r requirements.txt
```

2. Instalar Allure Commandline (una vez). Hace falta Java 8+ (`JAVA_HOME` configurado).

macOS:

```bash
brew install allure
```

Windows ([Scoop](https://scoop.sh/)):

```powershell
scoop install allure
```

Si usás Chocolatey:

```powershell
choco install allure
```

En cualquier OS, si tenés Node.js:

```bash
npm install -g allure-commandline
```

Comprobá la instalación con:

```bash
allure --version
```

Guías oficiales: [Windows](https://allurereport.org/docs/install-for-windows/), [macOS](https://allurereport.org/docs/install-for-macos/) y [Linux](https://allurereport.org/docs/install-for-linux/).

3. Correr la suite:

```bash
pytest
```

Para ejecutar contra bugs inyectados:

```bash
pytest --enable-bugs=easy
```

4. Abrir el dashboard:

```bash
allure serve reports/allure-results
```

5. Generar HTML estático:

```bash
allure generate reports/allure-results -o reports/allure-report --clean
```

El HTML queda en `reports/allure-report`. Esa carpeta no se versiona.

## Alcance

* Headers `X-Enable-Bugs` y `X-Candidate-Id`
* `GET /instruments`, `GET /search`
* `GET /portfolio`, `GET /orders`, `POST /orders`, `POST /reset`
* Órdenes MARKET: creación y efectos determinísticos sobre portfolio
* Órdenes LIMIT: creación en `PENDING` y consistencia de reservas
* Contrato OpenAPI de responses exitosos
* Aislamiento de estado por candidato

El detalle completo de escenarios, riesgos y criterios de aprobación se encuentra en el [Plan de pruebas](docs/test-plan.md).

## Fuera de alcance

* UI / React Native
* Resolución asíncrona de LIMIT a `FILLED`/`REJECTED` mediante polling
* Performance / SLA (no hay umbrales definidos)
* Tests diseñados específicamente para cada defecto conocido de `easy`/`medium`/`hard`. La suite valida contratos y reglas de negocio; los defectos inyectados deben emerger como consecuencia de esas validaciones.

## Priorización

1. Dinero y tenencias (cash, reservas, MARKET fill)
2. Aislamiento de estado y reset
3. Headers que habilitan o bloquean la API
4. Contrato de responses
5. Búsqueda y catálogo

## Órdenes LIMIT

El challenge indica que LIMIT nace `PENDING` y después puede quedar `PENDING`, pasar a `FILLED` o a `REJECTED` con un factor aleatorio.

La suite **no espera ni hace polling**.

Asserts estables:

* el `POST` crea la orden como `PENDING`;
* si al leer el historial sigue `PENDING`, el portafolio debe reflejar la reserva;
* si ya resolvió, el portafolio debe ser consistente con `FILLED` o `REJECTED`.

## Si no existiera `/reset`

En este entorno `/reset` es el Arrange de los tests que mutan estado.

En un entorno real sin reset:

* un `X-Candidate-Id` único por test;
* cuentas dedicadas de prueba;
* asserts relativos sobre cash y holdings cuando el estado previo no es controlable.

## Supuestos

* Status HTTP de creación de orden: `201` (el challenge no lo especifica; se observó en la API).
* Fórmula exacta de retorno diario y rendimiento %: no está en el challenge. El API de instrumentos no expone el retorno; la app lo calcularía. No se aserta una fórmula inventada.
* Search: el challenge solo dice “por ticker”. La suite cubre match por ticker completo y que los resultados pertenezcan al catálogo. Prefijo y case-insensitive se observan en `off` pero no se asertan: no están documentados.
* `id` en instrumentos no está listado en el párrafo de campos, pero `POST /orders` usa `instrument_id`. Se obtiene en runtime vía fixture, nunca hardcodeado.

## Estructura

```text
.
├── docs/
│   ├── test-plan.md       # Plan y estrategia de pruebas
│   └── findings.md        # Reporte de bugs y hallazgos
├── src/
│   ├── api/               # Cliente HTTP
│   ├── config/            # Base URL y configuración
│   ├── contracts/         # Validación OpenAPI
│   ├── testdata/          # Datos y constantes
│   └── utils/             # Utilidades y cálculos
├── tests/
│   ├── functional/
│   ├── contract/
│   └── non_functional/
└── README.md
```

## Hallazgos

Los defectos e inconsistencias detectados al ejecutar la suite contra los niveles de bugs inyectados se encuentran documentados en:

**[Reporte de hallazgos](docs/findings.md)**

Los tests se mantienen orientados al comportamiento esperado y no a defectos específicos, permitiendo que una misma suite sea ejecutada contra el golden path y contra los distintos niveles de bugs.
