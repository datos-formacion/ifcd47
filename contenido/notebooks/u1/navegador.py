"""Ajustes para ejecutar los cuadernos en el navegador (JupyterLite).

En un ordenador normal no hace nada. En el navegador (Pyodide):

* comprueba que el motor PGlite se puede cargar antes de la primera
  consulta, para dar un mensaje claro si no hay conexión;
* desactiva los colores en las salidas (NO_COLOR);
* ofrece ``reiniciar()``, que vuelve a cargar los módulos locales y
  limpia ``logging`` sin perder la base de datos.
"""
import importlib
import logging
import os
import sys

NAVEGADOR = sys.platform == "emscripten"
LOCALES = ("bd",)


def activar():
    os.environ["NO_COLOR"] = "1"
    if not NAVEGADOR:
        return
    import bd
    bd.activar()


def reiniciar():
    """Recarga los módulos locales salvo bd (que guarda la conexión)."""
    for h in logging.root.handlers[:]:
        logging.root.removeHandler(h)
    for nombre in list(sys.modules):
        if nombre in LOCALES or nombre.startswith("_"):
            continue
        mod = sys.modules[nombre]
        ruta = getattr(mod, "__file__", "") or ""
        if ruta.startswith(os.getcwd()):
            importlib.reload(mod)


async def comprobar():
    """Arranca el motor y muestra su versión."""
    import bd
    await bd.motor()
    print("PostgreSQL", (await bd.ejecutar("SHOW server_version")
                         ).splitlines()[2].strip(), "listo")
