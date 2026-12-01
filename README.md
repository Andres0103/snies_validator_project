# SNIES Validator

SNIES Validator es una aplicación de validación de archivos Excel utilizada
para comprobar la información reportada en formatos SNIES y de extensión.
Combina un motor de reglas configurable escrito en Python con una interfaz web
desarrollada en Angular.

## Contenido

- [Funciones principales](#funciones-principales)
- [Arquitectura](#arquitectura)
- [Plantillas configuradas](#plantillas-configuradas)
- [Requisitos](#requisitos)
- [Configuración inicial](#configuración-inicial)
- [Ejecución del sistema](#ejecución-del-sistema)
- [Uso de la API](#uso-de-la-api)
- [Uso por línea de comandos](#uso-por-línea-de-comandos)
- [Pruebas](#pruebas)
- [Resultados y almacenamiento](#resultados-y-almacenamiento)
- [Convenciones del proyecto](#convenciones-del-proyecto)

## Funciones principales

- Detecta automáticamente la plantilla representada por un archivo Excel.
- Valida nombres y estructuras de hojas, encabezados y tipos de datos.
- Comprueba campos obligatorios y reglas condicionales.
- Valida catálogos geográficos, académicos y administrativos.
- Ejecuta reglas de negocio entre filas y entre hojas relacionadas.
- Marca los errores y advertimientos en una copia del archivo Excel.
- Agrega comentarios explicativos a las celdas observadas.
- Genera reportes consolidados de validación en formato `.xlsx`.
- Permite procesar uno o varios archivos desde la interfaz web o la API.
- Conserva el historial de validaciones y sus resultados.

## Arquitectura

```text
.
├── backend/
│   ├── api/
│   │   ├── routes/          # Endpoints REST
│   │   ├── schemas/         # Modelos de entrada y respuesta
│   │   ├── services/        # Jobs y procesamiento de validaciones
│   │   └── storage/         # Archivos e información generada
│   ├── catalogs/            # Catálogos maestros en YAML
│   ├── core/                # Utilidades comunes
│   ├── entrada/             # Archivos Excel de ejemplo
│   ├── excel/               # Lectura, generación y marcado de Excel
│   ├── reports/             # Generación de reportes consolidados
│   ├── rules/               # Interpretación de reglas y perfiles
│   │   ├── patterns/        # Reglas globales en YAML
│   │   └── strategies/      # Estrategias de reconocimiento
│   ├── scripts/             # Utilidades de procesamiento por terminal
│   ├── templates/           # Configuración específica por plantilla
│   ├── validators/          # Validadores estructurales y post-hoc
│   ├── tests/               # Pruebas unitarias, integración y API
│   ├── main.py              # CLI para generación y validación
│   └── requirements.txt     # Dependencias del backend
├── frontend/
│   ├── public/              # Recursos públicos
│   └── src/app/
│       ├── core/            # API, modelos y servicios compartidos
│       ├── features/        # Validación, historial e incidencias
│       └── layout/          # Encabezado, menú y estructura principal
├── pytest.ini
└── README.md
```

El flujo principal es:

1. El cliente envía uno o varios archivos `.xlsx` a la API.
2. El sistema guarda los archivos originales y crea un job de validación.
3. Se identifica la plantilla a partir de las hojas y columnas disponibles.
4. Los validadores aplican configuración YAML y reglas de negocio.
5. Se generan copias marcadas, incidencias y un reporte consolidado.
6. Angular consulta el estado, el historial y las incidencias.

## Plantillas configuradas

Las configuraciones específicas se encuentran en
[`backend/templates/`](backend/templates/) y cubren las siguientes plantillas:

- Actividad cultural
- Admitidos
- Consultoría
- Cursos
- Educación continua
- Evento cultural
- Inscrito en programa
- Inscritos: relación de inscritos
- Proyectos de extensión
- Servicios de extensión

Las reglas compartidas y los perfiles generales están en
[`backend/rules/patterns/`](backend/rules/patterns/).

## Requisitos

### Backend

- Python 3.12 o compatible
- `pip`
- Las dependencias indicadas en
  [`backend/requirements.txt`](backend/requirements.txt)

### Frontend

- Node.js compatible con Angular 22
- npm

## Configuración inicial

Ejecute los siguientes comandos desde la raíz del repositorio en Windows
PowerShell.

### 1. Crear el entorno virtual del backend

```powershell
python -m venv backend\.venv
backend\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r backend\requirements.txt
```

Si PowerShell bloquea la activación del entorno:

```bat
backend\.venv\Scripts\activate.bat
```

### 2. Instalar el frontend

```powershell
cd frontend
npm install
```

Si `npm` solicita una actualización, utilice siempre la configuración
del proyecto antes de actualizar dependencias globales.

## Ejecución del sistema

### Iniciar el backend

Desde la raíz del repositorio:

```powershell
cd backend
python -m uvicorn api.main:app --reload --host 127.0.0.1 --port 8000
```

URLs disponibles:

- API: <http://127.0.0.1:8000>
- Documentación Swagger: <http://127.0.0.1:8000/docs>
- Comprobación de estado: <http://127.0.0.1:8000/api/health>

### Iniciar el frontend

En una segunda terminal:

```powershell
cd frontend
npm start
```

La interfaz estará disponible en <http://localhost:4200>.

El frontend espera que la API esté disponible en
`http://127.0.0.1:8000/api`, según
[`frontend/src/app/core/config/api.config.ts`](frontend/src/app/core/config/api.config.ts).

## Uso de la API

Todos los endpoints funcionales se registran bajo `/api`.

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/api/health` | Comprueba el estado de la API |
| `POST` | `/api/validaciones` | Recibe uno o varios archivos `.xlsx` |
| `GET` | `/api/validaciones` | Consulta el historial general |
| `GET` | `/api/validaciones?modulo=extension` | Filtra el historial de extensión |
| `GET` | `/api/validaciones?modulo=snies` | Filtra el historial SNIES |
| `GET` | `/api/validaciones/{id}` | Consulta el estado y progreso |
| `GET` | `/api/validaciones/{id}/errores` | Consulta errores y advertencias |
| `GET` | `/api/validaciones/{id}/reporte` | Descarga el reporte consolidado |
| `GET` | `/api/validaciones/{id}/archivos/{filename}` | Descarga un Excel marcado |

La carga se realiza con el campo multipart `archivos`.

Ejemplo desde PowerShell o `cmd`:

```bat
curl -X POST "http://127.0.0.1:8000/api/validaciones" ^
  -F "archivos=@backend\entrada\Cursos.xlsx"
```

También puede enviar varios archivos en una misma petición:

```bat
curl -X POST "http://127.0.0.1:8000/api/validaciones" ^
  -F "archivos=@backend\entrada\Cursos.xlsx" ^
  -F "archivos=@backend\entrada\Actividad_cultural.xlsx"
```

## Uso por línea de comandos

El CLI principal ofrece dos modos.

### Generar plantillas con validaciones nativas

```powershell
python backend\main.py <carpeta_entrada> <carpeta_salida>
```

Ejemplo:

```powershell
python backend\main.py backend\entrada backend\salida
```

Este modo carga las plantillas de entrada, agrega las validaciones
configuradas y genera `reporte_generacion_validaciones.xlsx`.

### Validar archivos diligenciados

```powershell
python backend\main.py --post-hoc <carpeta_entrada> <carpeta_salida>
```

Ejemplo:

```powershell
python backend\main.py --post-hoc backend\entrada backend\salida
```

Este modo genera archivos marcados con `_marcado.xlsx` al final del nombre y
un informe consolidado `reporte_validacion_post_hoc.xlsx`.

Existe además una utilidad alternativa para validación post-hoc versionada:

```powershell
python backend\scripts\validar_archivos.py backend\entrada backend\salida
```

En este script cada archivo generado recibe un nombre consecutivo como
`Cursos_validado_v1.xlsx`.

## Pruebas

Las pruebas usan `pytest` y están organizadas por responsabilidad dentro de
[`backend/tests/`](backend/tests/):

- `unit/`: validadores y reglas individuales.
- `integration/`: integración entre lectura, configuración y validación.
- `api/`: rutas, esquemas y servicios REST.
- `end_to_end/`: validación completa de libros.
- `regression/`: defectos previamente corregidos.
- `diagnostics/`: controles y herramientas de diagnóstico.

Ejecutar todas las pruebas del backend desde la raíz:

```powershell
python -m pytest
```

Ejecutar un conjunto específico:

```powershell
python -m pytest backend/tests/unit
python -m pytest backend/tests/api
python -m pytest backend/tests/integration/test_post_hoc_integration.py
```

Ejecutar las pruebas del frontend:

```powershell
cd frontend
npm test
```

Crear el compilado de producción del frontend:

```powershell
npm run build
```

Los artefactos se generan en `frontend/dist/`.

## Resultados y almacenamiento

Las ejecuciones realizadas por la API se almacenan en:

```text
backend/api/storage/<validation-id>/
```

Cada operación puede contener:

- `originales/`: archivos Excel recibidos.
- `marcados/`: copias con errores y advertencias resaltados.
- `errores.json`: incidencias serializadas.
- `input.json`: información de los archivos y plantillas procesadas.
- `metadata.json`: estado, progreso y tiempos de la validación.
- `reporte_validacion.xlsx`: reporte consolidado disponible al finalizar.

Los resultados generados por la API y los Excel de salida están excluidos del
control de versiones mediante [`.gitignore`](.gitignore).

## Convenciones del proyecto

- Mantenga las reglas de una plantilla dentro de su carpeta en
  `backend/templates/<nombre_plantilla>/`.
- Mantenga los catálogos compartidos en `backend/catalogs/`.
- Use nombres y rutas en minúsculas para las carpetas del backend y frontend.
- Agregue pruebas junto a la categoría correspondiente en `backend/tests/`.
- No modifique manualmente los archivos dentro de `backend/api/storage/`.
- Los archivos originales no deben sobrescribirse durante las validaciones.
