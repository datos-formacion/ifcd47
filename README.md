# IFCD47 · Programación con SQL y bases de datos relacionales

Recursos interactivos de la especialidad formativa **IFCD47**
(200 horas, familia Informática y comunicaciones). Los códigos QR del
libro llevan a estas páginas:

| Código | Tipo | Recurso |
|---|---|---|
| U1-01 | Ejecuta | Cuaderno de la unidad 1: diseño, claves y normalización |
| U1-02 | Compruébalo | Test de la unidad 1 |
| U2-01 | Ejecuta | Cuaderno de la unidad 2: consultas, transacciones y PL/pgSQL |
| U2-02 | Compruébalo | Test de la unidad 2 |

Web: <https://datos-formacion.github.io/ifcd47/>

## Cómo funcionan los cuadernos

Los cuadernos se abren en **JupyterLite** y se ejecutan en el navegador,
sin instalar nada. Las celdas que empiezan por `%%sql` se ejecutan en
**PostgreSQL 19** compilado a WebAssembly
([PGlite](https://pglite.dev) 0.6.1), que se descarga de jsDelivr la
primera vez. Las salidas tienen el formato de `psql` y coinciden con las
del libro.

En un ordenador, los mismos cuadernos funcionan con Jupyter y
Python 3.14 de dos maneras:

- con Node 22: ejecuta `npm install` dentro de la carpeta `motor/` del
  cuaderno y se usará PGlite bajo Node;
- con un servidor PostgreSQL propio: define la variable `IFCD47_DSN`
  (por ejemplo, `postgresql://usuario@localhost/academia`) e instala
  `psycopg`.

## Estructura

- `contenido/notebooks/uN/`: cada cuaderno con sus módulos (`bd.py`,
  `navegador.py`), el motor (`motor/`) y los datos (`academia.sql`).
- `contenido/tests/`: preguntas de los tests de autoevaluación.
- `recursos.csv`: código, tipo, título y destino de cada recurso.
- `herramientas/construir.py`: genera la web en `_site/`; con
  `--sin-lab --libro main.tex` regenera el bloque de recursos del libro.
- `.github/workflows/pages.yml`: ejecuta los cuadernos con Python 3.14
  y publica la web en GitHub Pages.

## Datos

Todos los datos son de elaboración propia. Los nombres de personas,
centros, cursos y empresas son ficticios, y los correos usan el dominio
reservado `.example`.

## Aviso

Este sitio no es un sitio oficial del SEPE ni de FUNDAE. No usa cookies
ni recoge, guarda o envía ningún dato: los tests se corrigen en el propio
navegador y las bases de datos de los cuadernos viven solo en la memoria
de la pestaña.
