# SNIES Validator

SNIES Validator is a web application for validating Excel workbooks used in
SNIES and university extension reporting processes. It combines a configurable
Python validation engine with an Angular frontend.

The system automatically identifies each workbook, applies template-specific
and shared rules, marks Excel cells with detected issues, and generates a
consolidated validation report.

## Table of contents

- [Features](#features)
- [Project structure](#project-structure)
- [Supported templates](#supported-templates)
- [Requirements](#requirements)
- [Initial setup](#initial-setup)
- [Running the application](#running-the-application)
- [REST API](#rest-api)
- [Command-line usage](#command-line-usage)
- [Testing](#testing)
- [Output and storage](#output-and-storage)

## Features

- Automatic workbook/template detection.
- Validation of sheet names, workbook structure, headers, and data types.
- Required-field and conditional-rule validation.
- Validation against geographic, academic, and administrative catalogs.
- Cross-row and cross-sheet business rules.
- Cell highlighting for errors and warnings in marked workbook copies.
- Explanatory comments on affected cells.
- Consolidated `.xlsx` validation reports.
- Single or batch workbook uploads through the web interface or REST API.
- Validation history, status, progress, issues, and artifact downloads.

## Project structure

```text
.
├── backend/
│   ├── api/
│   │   ├── routes/          # REST endpoints
│   │   ├── schemas/         # API request and response models
│   │   ├── services/        # Validation jobs and processing
│   │   └── storage/         # Jobs and generated artifacts
│   ├── catalogs/            # Shared YAML reference catalogs
│   ├── core/                # Shared utilities
│   ├── database/            # Optional Oracle database integration
│   ├── entrada/             # Example input workbooks
│   ├── excel/               # Workbook reading and writing
│   ├── reports/             # Consolidated report generation
│   ├── rules/               # Profiles and shared rule patterns
│   ├── scripts/             # Command-line utilities
│   ├── templates/           # Template-specific YAML configurations
│   ├── validators/          # Structural and post-hoc validators
│   ├── tests/               # Unit, integration, API, and regression tests
│   ├── main.py              # Command-line entry point
│   └── requirements.txt     # Backend dependencies
├── frontend/
│   ├── public/              # Public assets
│   └── src/app/
│       ├── core/            # API configuration, models, and services
│       ├── features/        # Dashboard, validation, history, and issues
│       └── layout/          # Header, sidebar, and main layout
├── pytest.ini
└── README.md
```

The main processing flow is:

1. The Angular client uploads one or more `.xlsx` files.
2. FastAPI stores the originals and creates a validation job.
3. The engine identifies each workbook template.
4. YAML configurations and Python validators process the workbook data.
5. The system creates marked copies, issue records, and a consolidated report.
6. The frontend displays status, progress, history, and issues.

## Supported templates

Template configurations are located in
[`backend/templates/`](backend/templates/) and currently include:

- Student activity and cultural activity
- Admitidos
- Consultoría
- Cursos
- Educación continua
- Estudiantes de primer curso
- Evento cultural
- Graduados
- Inscrito en programa
- Inscritos: relación de inscritos
- Matriculados
- Participante
- Proyectos de extensión
- Recurso histórico
- Servicios de extensión
- Actividad de bienestar

Shared catalogs are stored in
[`backend/catalogs/`](backend/catalogs/), and shared rule patterns are in
[`backend/rules/`](backend/rules/).

## Requirements

### Backend

- Python 3.12 or compatible
- `pip`
- Backend packages from
  [`backend/requirements.txt`](backend/requirements.txt)

### Frontend

- Node.js and npm
- Angular CLI 22.x

## Initial setup

Run the following commands from the repository root in Windows PowerShell.

### 1. Create the backend virtual environment

```powershell
python -m venv backend\.venv
backend\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r backend\requirements.txt
```

If PowerShell blocks virtual environment activation:

```bat
backend\.venv\Scripts\activate.bat
```

### 2. Install frontend dependencies

```powershell
cd frontend
npm install
cd ..
```

## Running the application

### Start the backend

From the repository root:

```powershell
cd backend
python -m uvicorn api.main:app --reload --host 127.0.0.1 --port 8000
```

Available URLs:

- API: <http://127.0.0.1:8000>
- Swagger documentation: <http://127.0.0.1:8000/docs>
- Health check: <http://127.0.0.1:8000/api/health>

### Start the frontend

Open a second terminal from the repository root:

```powershell
cd frontend
npm start
```

The web interface is available at <http://localhost:4200/>.

The frontend API base URL is configured in
[`frontend/src/app/core/config/api.config.ts`](frontend/src/app/core/config/api.config.ts)
as `http://127.0.0.1:8000/api`.

## REST API

Validation routes are registered under `/api`.

| Method | Route | Description |
|---|---|---|
| `GET` | `/api/health` | Checks API availability |
| `POST` | `/api/validaciones` | Uploads one or more `.xlsx` files |
| `GET` | `/api/validaciones` | Lists validation history |
| `GET` | `/api/validaciones?modulo=extension` | Filters extension history |
| `GET` | `/api/validaciones?modulo=snies` | Filters SNIES history |
| `GET` | `/api/validaciones/{id}` | Gets status and progress |
| `GET` | `/api/validaciones/{id}/errores` | Gets errors and warnings |
| `GET` | `/api/validaciones/{id}/reporte` | Downloads the consolidated report |
| `GET` | `/api/validaciones/{id}/archivos/{filename}` | Downloads a marked workbook |

Uploads use the multipart field name `archivos`.

PowerShell example:

```powershell
curl.exe -X POST "http://127.0.0.1:8000/api/validaciones" `
  -F "archivos=@backend\entrada\Cursos.xlsx"
```

Multiple files can be uploaded in one request:

```powershell
curl.exe -X POST "http://127.0.0.1:8000/api/validaciones" `
  -F "archivos=@backend\entrada\Cursos.xlsx" `
  -F "archivos=@backend\entrada\Actividad_cultural.xlsx"
```

## Command-line usage

### Generate native Excel validations

This mode loads workbook templates, adds configured validations, and writes
the processed workbooks plus a generation report.

```powershell
python backend\main.py backend\entrada backend\salida
```

Output includes:

- A processed copy of each input workbook.
- `reporte_generacion_validaciones.xlsx`

### Validate completed workbooks

This mode detects templates, validates the populated data, and creates marked
workbook copies plus a consolidated report.

```powershell
python backend\main.py --post-hoc backend\entrada backend\salida
```

Output includes:

- Marked workbooks with the `_marcado.xlsx` suffix.
- `reporte_validacion_post_hoc.xlsx`

An additional versioned post-hoc utility is available:

```powershell
python backend\scripts\validar_archivos.py backend\entrada backend\salida
```

## Testing

Backend tests are organized under
[`backend/tests/`](backend/tests/):

- `unit/`: validators and individual rules.
- `integration/`: validation pipelines and file handling.
- `api/`: REST routes, schemas, and services.
- `end_to_end/`: complete workbook validation.
- `regression/`: previously detected defects.
- `diagnostics/`: diagnostic helpers.

Run the complete backend test suite from the repository root:

```powershell
python -m pytest
```

Run selected test groups:

```powershell
python -m pytest backend/tests/unit
python -m pytest backend/tests/api
python -m pytest backend/tests/integration/test_post_hoc_integration.py
```

Run frontend tests:

```powershell
cd frontend
npm test
```

Build the frontend for production:

```powershell
npm run build
```

Build output is written to `frontend/dist/`.

## Output and storage

API validation jobs are stored by UUID under:

```text
backend/api/storage/<validation-id>/
```

Each job may contain:

- `originales/`: uploaded source workbooks.
- `marcados/`: copies with errors and warnings marked.
- `errores.json`: serialized validation issues.
- `input.json`: detected files and template information.
- `metadata.json`: status, progress, and timestamps.
- `reporte_validacion.xlsx`: consolidated report.

Generated storage and workbook outputs are excluded by
[`.gitignore`](.gitignore). Do not edit files in `backend/api/storage/`
manually.
