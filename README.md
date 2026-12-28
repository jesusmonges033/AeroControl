# AeroControl — Air Operations Management System

**Aplicación web de gestión de operaciones aéreas para aviación privada y ejecutiva.**

Proyecto académico de Ingeniería en Informática, Universidad Americana (Paraguay), desarrollado en noviembre de 2026. Integra mi interés por la aviación con el desarrollo de software y el diseño de bases de datos.

![Panel principal de AeroControl](docs/screenshots/02_dashboard.png)

## Funcionalidades

- Dashboard de operaciones con indicadores de flota, pilotos y vuelos.
- Gestión CRUD de aeronaves, tipos de aeronave, pilotos, aeropuertos y clientes.
- Programación de vuelos y seguimiento de estados: programado, en curso, finalizado y cancelado.
- Validación de conflictos de horarios de aeronaves y pilotos, integridad referencial y reglas de transición de estados.
- Inicio de sesión, contraseñas almacenadas mediante hash, protección CSRF y permisos según rol: administrador, operador y consulta.
- Búsqueda, filtros y una interfaz web adaptable.
- Datos de demostración ficticios y persistencia en PostgreSQL.

## Tecnologías

Python 3.12 · Flask · SQLAlchemy · PostgreSQL · Jinja2 · Bootstrap 5.3.3 · HTML · CSS · JavaScript · pytest

## Capturas

| Inicio de sesión | Gestión de vuelos |
| --- | --- |
| ![Inicio de sesión](docs/screenshots/01_login.png) | ![Listado de vuelos](docs/screenshots/07_vuelos.png) |

![Formulario para programar un vuelo](docs/screenshots/09_programar_vuelo.png)

Capturas del sistema funcionando durante la entrega académica con datos ficticios.

## Arquitectura

```text
AeroControl/
├── app/
│   ├── models/       # Entidades y relaciones
│   ├── routes/       # Controladores
│   ├── templates/    # Vistas Jinja2
│   ├── static/       # CSS, JS y recursos locales
│   ├── services.py   # Reglas y transacciones
│   ├── seed.py       # Datos ficticios de demostración
│   └── cli.py        # Comandos de inicialización
├── database/         # Esquema SQL
├── docs/screenshots/ # Capturas
├── tests/            # Pruebas de integración
├── .env.example
├── config.py
├── requirements.txt
└── run.py
```

La base relacional contiene ocho tablas: roles, usuarios, tipos de aeronave, aeronaves, pilotos, aeropuertos, clientes y vuelos.

## Instalación local (Windows)

Requisitos: Python 3.12, PostgreSQL 16 y una terminal PowerShell. pgAdmin 4 es opcional para administrar la base de datos.

### 1. Crear una base de datos

Conectarse como administrador de PostgreSQL a la base `postgres` y ejecutar por separado, reemplazando la contraseña del ejemplo:

```sql
CREATE ROLE aerocontrol LOGIN PASSWORD 'CAMBIAR_CLAVE';
```

```sql
CREATE DATABASE aerocontrol OWNER aerocontrol ENCODING 'UTF8';
```

La segunda sentencia debe ejecutarse fuera de una transacción. No se necesitan privilegios de superusuario para la cuenta de la aplicación.

### 2. Instalar dependencias

Desde la carpeta que contiene `run.py`:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Si PowerShell bloquea la activación, utilizar `.\.venv\Scripts\python.exe` en lugar de `python` en los siguientes comandos.

### 3. Configurar las variables de entorno

```powershell
Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
```

Editar `.env` con la contraseña de PostgreSQL en `DATABASE_URL`, la clave aleatoria generada en `SECRET_KEY` y tres contraseñas únicas (10–128 caracteres) para `DEMO_ADMIN_PASSWORD`, `DEMO_OPERATOR_PASSWORD` y `DEMO_READER_PASSWORD`. Si la contraseña de PostgreSQL contiene caracteres reservados de URL, codificarlos en la URI.

**Nunca publicar el archivo .env ni una copia de la base con datos privados.**

### 4. Inicializar y ejecutar

```powershell
python -m flask --app run init-db
python -m flask --app run seed-demo
python -m flask --app run check-db
python run.py
```

Abrir http://127.0.0.1:5000. Iniciar sesión con `admin`, `operador` o `consulta` y la contraseña configurada para esa cuenta antes de ejecutar `seed-demo`. La carga de demostración no modifica las contraseñas de cuentas existentes.

El servidor local tiene debug desactivado. Los horarios de los vuelos se ingresan en UTC.

## Pruebas

La suite usa PostgreSQL real. Crear una base independiente y descartable, propiedad de aerocontrol:

```sql
CREATE DATABASE aerocontrol_test OWNER aerocontrol ENCODING 'UTF8';
```

```powershell
python -m pip install -r requirements-dev.txt
$env:TEST_DATABASE_URL="postgresql+psycopg://aerocontrol:CAMBIAR_CLAVE@localhost:5432/aerocontrol_test"
python -m pytest tests -q
```

**Atención:** las pruebas eliminan y recrean tablas en esa base; nunca usar la base de desarrollo o producción. Se exige que su nombre termine en `_test`. Las contraseñas fijas que aparecen en las pruebas son fixtures de esa base aislada, no credenciales de instalación.

## Alcance

Prototipo académico para uso local, con datos de demostración. No sustituye sistemas certificados de despacho, navegación ni control aéreo. No se ofrece como servicio operativo ni como sistema listo para producción.

## English summary

AeroControl is an academic web application for private and executive aviation operations management. It combines a relational PostgreSQL database with a Flask backend, role-based access, CRUD modules, flight scheduling, and conflict validation. The repository includes screenshots and automated integration tests. It is a local educational prototype, not a certified aviation system.

**Portfolio:** [Jesús Monges — GitHub](https://github.com/jesusmonges033)
