# Git Evidencer

[![Python 3.13+](https://img.shields.io/badge/python-3.13+-blue.svg)](https://www.python.org/downloads/)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)

Git Evidencer es una herramienta de línea de comandos (CLI) diseñada para generar capturas de pantalla (PNG) de informes de actividad de Git. Facilita la creación de evidencias de trabajo basadas en los commits realizados en un periodo específico.

## Características

- Generación de informes de actividad de Git filtrados por autor y mes.
- Renderizado de los informes en imágenes PNG con soporte para colores ANSI.
- Configuración persistente para evitar repetir parámetros comunes (email, nombre del autor, etc.).
- Soporte para múltiples proyectos.

## Instalación

Se recomienda el uso de [uv](https://github.com/astral-sh/uv) para la gestión del proyecto.

### Instalación local para desarrollo

```bash
git clone <url-del-repositorio>
cd git-evidencer
uv sync
```

### Uso directo con uv

```bash
uv run git-evidencer --help
```

## Uso del CLI

El CLI ofrece tres comandos principales: `configure`, `report` y `generate`.

### 1. Configuración

Configura tus datos predeterminados para no tener que pasarlos en cada comando:

```bash
uv run git-evidencer configure --email tu.email@basetis.com --author "Tu Nombre" --output-dir ~/Evidencias
```

### 2. Generar Informe en Terminal

Muestra el informe de actividad directamente en la terminal sin generar imagen:

```bash
uv run git-evidencer report --month 2024-02
```

### 3. Generar Evidencia (PNG)

Genera la captura de pantalla del informe:

```bash
uv run git-evidencer generate --month 2024-02 --project "MiProyecto"
```

## Desarrollo y Contribución

### Estructura del Proyecto

- `src/git_evidencer/core.py`: Lógica central (generación de informes, renderizado de imágenes, gestión de configuración).
- `src/git_evidencer/script/cli.py`: Interfaz de línea de comandos.
- `tests/`: Tests unitarios e integración.

### Ejecución de Tests

```bash
uv run pytest
```

### Calidad de Código

Este proyecto utiliza `pre-commit` para asegurar la calidad del código. Para instalar los hooks:

```bash
uv run pre-commit install
```

Los hooks incluyen:
- `ruff`: Linter y formateador.
- `commitizen`: Verificación de mensajes de commit siguiendo el estándar de commits convencionales.
- `pytest`: Ejecución de tests antes de cada push.

### Cómo contribuir

1. Crea una rama para tu funcionalidad o corrección: `git checkout -b feat/nueva-funcionalidad`.
2. Realiza tus cambios siguiendo los [commits convencionales](https://www.conventionalcommits.org/).
3. Asegúrate de que los tests pasen.
4. Abre un Merge Request detallando tus cambios.

## Licencia

Este proyecto es propiedad de Basetis.
