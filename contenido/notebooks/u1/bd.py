"""Ejecuta SQL en PostgreSQL y muestra el resultado como psql.

Motores, por orden de preferencia:

* navegador (Pyodide): PGlite, PostgreSQL compilado a WebAssembly;
* ordenador con la variable IFCD47_DSN: un servidor PostgreSQL real,
  mediante psycopg;
* ordenador sin esa variable: PGlite bajo Node (motor/puente.mjs).

Todas las salidas se dan en texto, tal como las envía el servidor, y
se formatean igual que psql con ``\\pset null '(null)'``.
"""
import base64
import json
import os
import subprocess
import sys
from pathlib import Path

NAVEGADOR = sys.platform == "emscripten"
PGLITE_URL = ("https://cdn.jsdelivr.net/npm/@electric-sql/"
              "pglite@0.6.1/dist/index.js")
NULO = "(null)"
NUMERICOS = {20, 21, 23, 26, 700, 701, 790, 1700}
CON_ESTADO = ("INSERT", "UPDATE", "DELETE", "MERGE")

_motor = None
_dir_motor = Path(os.environ.get("IFCD47_MOTOR",
                                  Path(__file__).parent / "motor"))


# ---------------------------------------------------------------- SQL
def dividir(texto):
    """Parte un guion en sentencias, como hace psql.

    Respeta comentarios, cadenas, identificadores entre comillas y
    cuerpos entre dólares ($$ ... $$).
    """
    sentencias, actual, i, n = [], [], 0, len(texto)
    while i < n:
        c = texto[i]
        if texto.startswith("--", i):
            j = texto.find("\n", i)
            j = n if j < 0 else j
            actual.append(texto[i:j])
            i = j
        elif texto.startswith("/*", i):
            j = texto.find("*/", i + 2)
            j = n if j < 0 else j + 2
            actual.append(texto[i:j])
            i = j
        elif c in "'\"":
            j = i + 1
            escape = c == "'" and i > 0 and texto[i - 1] in "eE"
            while j < n:
                if escape and texto[j] == "\\":
                    j += 2
                    continue
                if texto[j] == c:
                    if j + 1 < n and texto[j + 1] == c:
                        j += 2
                        continue
                    break
                j += 1
            actual.append(texto[i:j + 1])
            i = j + 1
        elif c == "$":
            j = i + 1
            while j < n and (texto[j].isalnum() or texto[j] == "_"):
                j += 1
            if j < n and texto[j] == "$" and not texto[i + 1:j][:1].isdigit():
                marca = texto[i:j + 1]
                fin = texto.find(marca, j + 1)
                fin = n if fin < 0 else fin + len(marca)
                actual.append(texto[i:fin])
                i = fin
            else:
                actual.append(c)
                i += 1
        elif c == ";":
            sentencias.append("".join(actual).strip())
            actual = []
            i += 1
        else:
            actual.append(c)
            i += 1
    resto = "".join(actual).strip()
    if resto:
        sentencias.append(resto)
    return [s for s in sentencias if _tiene_codigo(s)]


def _tiene_codigo(s):
    for linea in s.splitlines():
        linea = linea.strip()
        if linea and not linea.startswith("--"):
            return True
    return False


# ------------------------------------------------------------- formato
def tabla(campos, filas):
    nombres = [c[0] for c in campos]
    derecha = [c[1] in NUMERICOS for c in campos]
    celdas = [[NULO if v is None else v for v in f] for f in filas]
    anchos = [max([len(nombres[k])] + [len(f[k]) for f in celdas])
              for k in range(len(nombres))]
    cab = []
    for k, nombre in enumerate(nombres):
        izq = (anchos[k] - len(nombre)) // 2
        cab.append(" " * izq + nombre.ljust(anchos[k] - izq))
    lineas = [" " + " | ".join(cab)]
    lineas.append("+".join("-" * (a + 2) for a in anchos))
    for f in celdas:
        partes = [v.rjust(anchos[k]) if derecha[k] else v.ljust(anchos[k])
                  for k, v in enumerate(f)]
        lineas.append(" " + " | ".join(partes))
    total = len(filas)
    lineas.append(f"({total} row{'' if total == 1 else 's'})")
    return "\n".join(x.rstrip() for x in lineas) + "\n"


def _diag(d):
    sev = d["severidad"]
    trozos = [f"{sev}:  {d['mensaje']}"]
    if d.get("detalle"):
        trozos.append(f"DETAIL:  {d['detalle']}")
    if d.get("pista"):
        trozos.append(f"HINT:  {d['pista']}")
    if d.get("contexto") and sev not in ("NOTICE", "INFO", "WARNING",
                                         "LOG", "DEBUG"):
        trozos.append(f"CONTEXT:  {d['contexto']}")
    return "\n".join(trozos)


def formatear(res):
    salida = []
    for e in res["estado"]:
        if "aviso" in e:
            salida.append(_diag(e["aviso"]))
            continue
        if e["campos"]:
            salida.append(tabla(e["campos"], e["filas"]))
            if e["etiqueta"].startswith(CON_ESTADO):
                salida.append(e["etiqueta"])
        else:
            salida.append(e["etiqueta"])
    if res["error"]:
        salida.append(_diag(res["error"]))
    return "\n".join(salida)


# -------------------------------------------------------------- motores
class _Node:
    def __init__(self):
        puente = _dir_motor / "puente.mjs"
        self.p = subprocess.Popen(
            ["node", str(puente)], cwd=_dir_motor, text=True,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            encoding="utf-8")

    async def ejecutar(self, sql):
        self.p.stdin.write(json.dumps({"sql": sql}) + "\n")
        self.p.stdin.flush()
        return json.loads(self.p.stdout.readline())

    def cerrar(self):
        self.p.stdin.close()
        self.p.wait()


class _Navegador:
    async def iniciar(self):
        import js
        from pyodide.code import run_js
        importar = run_js("(u) => import(u)")
        url = getattr(js.globalThis, "PGLITE_URL", None) or PGLITE_URL
        self.pg = await importar(url)
        codigo = (_dir_motor / "motor.mjs").read_bytes()
        datos = base64.b64encode(codigo).decode()
        self.m = await importar("data:text/javascript;base64," + datos)
        self.db = await self.m.crear(self.pg.PGlite)
        return self

    async def ejecutar(self, sql):
        texto = await self.m.ejecutar(self.db, self.pg.protocol, sql)
        return json.loads(texto)

    def cerrar(self):
        pass


class _Psycopg:
    def __init__(self, dsn):
        import psycopg
        self.cx = psycopg.connect(dsn, autocommit=True)
        self.avisos = []
        # El diagnóstico solo es válido durante la llamada: se copia ya.
        self.cx.add_notice_handler(
            lambda d: self.avisos.append(self._d(d)))

    @staticmethod
    def _d(diag, sev=None):
        return {"severidad": sev or diag.severity_nonlocalized,
                "codigo": diag.sqlstate, "mensaje": diag.message_primary,
                "detalle": diag.message_detail, "pista": diag.message_hint,
                "contexto": diag.context}

    async def ejecutar(self, sql):
        import psycopg
        res = {"estado": [], "error": None}
        self.avisos.clear()
        cur = self.cx.cursor(binary=False)
        try:
            cur.execute(sql.encode(), prepare=False)
        except psycopg.Error as e:
            for a in self.avisos:
                res["estado"].append({"aviso": a})
            res["error"] = self._d(e.diag)
            return res
        for a in self.avisos:
            res["estado"].append({"aviso": a})
        campos = [[c.name, c.type_code] for c in cur.description or []]
        filas = []
        if cur.description:
            pg = cur.pgresult
            filas = [[None if pg.get_value(f, k) is None
                      else pg.get_value(f, k).decode()
                      for k in range(pg.nfields)]
                     for f in range(pg.ntuples)]
        res["estado"].append({"etiqueta": cur.statusmessage,
                              "campos": campos, "filas": filas})
        return res

    def cerrar(self):
        self.cx.close()


async def motor():
    global _motor
    if _motor is None:
        if NAVEGADOR:
            _motor = await _Navegador().iniciar()
        elif os.environ.get("IFCD47_DSN"):
            _motor = _Psycopg(os.environ["IFCD47_DSN"])
        else:
            _motor = _Node()
    return _motor


async def ejecutar(texto):
    """Ejecuta un guion y devuelve su salida, sentencia a sentencia."""
    m = await motor()
    trozos = []
    for s in dividir(texto):
        trozos.append(formatear(await m.ejecutar(s)))
    return "\n".join(trozos).rstrip("\n")


async def sql(texto):
    print(await ejecutar(texto))


async def guion(fichero, esquema=None):
    """Ejecuta un fichero .sql sin mostrar nada salvo los errores.

    Con ``esquema``, crea las tablas en ese esquema y deja la ruta de
    búsqueda como estaba.
    """
    texto = Path(fichero).read_text(encoding="utf-8")
    if esquema:
        texto = (f"CREATE SCHEMA {esquema}; SET search_path TO {esquema};"
                 f"\n{texto};\nRESET search_path;")
    salida = await ejecutar(texto)
    errores = [x for x in salida.splitlines() if x.startswith("ERROR")]
    print("\n".join(errores) if errores
          else f"{Path(fichero).name}: correcto")


def cerrar():
    global _motor
    if _motor is not None:
        _motor.cerrar()
        _motor = None


# --------------------------------------------------- celdas %%sql
def _celdas_sql(lineas):
    if lineas and lineas[0].strip() == "%%sql":
        cuerpo = "".join(lineas[1:])
        return [f"await __import__('bd').sql({cuerpo!r})\n"]
    return lineas


def activar():
    """Permite escribir celdas que empiezan por %%sql en Jupyter."""
    try:
        from IPython import get_ipython
    except ImportError:
        return
    ip = get_ipython()
    if ip is None:
        return
    if _celdas_sql not in ip.input_transformers_cleanup:
        ip.input_transformers_cleanup.insert(0, _celdas_sql)
