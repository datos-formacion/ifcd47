"""Construye la web de recursos de IFCD47.

  python herramientas/construir.py
      Genera _site/: JupyterLite con los cuadernos (lab/), una página por
      recurso (u1-01/, u1-02/...) y la portada.

  python herramientas/construir.py --sin-lab --libro main.tex
      Solo regenera el bloque de recursos del libro (\\defrecurso) entre
      %%% INICIO recursos y %%% FIN recursos.
"""
import argparse
import csv
import html
import json
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
URL = "https://datos-formacion.github.io/ifcd47"
SITIO = RAIZ / "_site"


def recursos():
    with open(RAIZ / "recursos.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter=";"))


def bloque_libro(libro):
    texto = Path(libro).read_text(encoding="utf-8")
    ini, fin = "%%% INICIO recursos", "%%% FIN recursos"
    a, b = texto.index(ini) + len(ini), texto.index(fin)
    lineas = [f"\\defrecurso{{{r['codigo']}}}{{{r['tipo']}}}"
              f"{{{r['titulo']}}}{{{URL}/{r['codigo']}}}"
              for r in recursos()]
    nuevo = texto[:a] + "\n" + "\n".join(lineas) + "\n" + texto[b:]
    Path(libro).write_text(nuevo, encoding="utf-8")
    print(f"{len(lineas)} recursos escritos en {libro}")


ESTILO = """
:root{--acento:#d9472b;--tinta:#263548;--suave:#fbf0ec;--gris:#6b7480}
*{box-sizing:border-box}
body{margin:0;font:17px/1.55 system-ui,-apple-system,"Segoe UI",
 Roboto,"Lato",sans-serif;color:var(--tinta);background:#fff}
main{max-width:760px;margin:0 auto;padding:28px 18px 60px}
h1{font-size:1.6rem;margin:.2em 0 .1em}
.marca{color:var(--acento);font-weight:700;letter-spacing:.04em}
.raya{width:48px;height:3px;background:var(--acento);margin:10px 0 22px}
.pregunta{background:var(--suave);border-radius:12px;padding:16px 18px;
 margin:16px 0}
.pregunta h2{font-size:1.02rem;margin:0 0 10px}
.num{color:var(--acento);margin-right:.4em}
button.op{display:block;width:100%;text-align:left;margin:6px 0;
 padding:9px 12px;border:1px solid #d8c9c3;border-radius:8px;
 background:#fff;color:var(--tinta);font:inherit;cursor:pointer}
button.op:hover:not(:disabled){border-color:var(--acento)}
button.op:disabled{cursor:default}
button.op.bien{border-color:#2e7d4f;background:#e8f4ec}
button.op.mal{border-color:var(--acento);background:#fbe3dd}
.expl{margin-top:8px;font-size:.95rem;display:none}
.expl b{color:var(--acento)}
.repasa{color:var(--gris);font-size:.9rem}
#marcador{position:sticky;top:0;background:#fff;padding:8px 0;
 border-bottom:1px solid #eee;font-weight:700}
a{color:var(--acento)}
.aviso{color:var(--gris);font-size:.85rem;margin-top:40px}
li{margin:6px 0}
"""

AVISO = ("Recursos de la especialidad formativa IFCD47. No es un sitio "
         "oficial del SEPE ni de FUNDAE. No usa cookies ni recoge, guarda "
         "o envía ningún dato.")


def pagina(titulo, cuerpo, guion=""):
    return f"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(titulo)}</title><style>{ESTILO}</style></head>
<body><main>{cuerpo}<p class="aviso">{AVISO}</p></main>{guion}</body>
</html>
"""


def test(r):
    datos = json.loads((RAIZ / "contenido" / r["destino"]).read_text(
        encoding="utf-8"))
    bloques = []
    for i, q in enumerate(datos["preguntas"], 1):
        ops = "".join(
            f'<button class="op" data-ok="{int(k == q["c"])}">'
            f'{html.escape(o)}</button>' for k, o in enumerate(q["o"]))
        bloques.append(
            f'<section class="pregunta"><h2><span class="num">{i}.</span>'
            f'{html.escape(q["p"])}</h2>{ops}<div class="expl">'
            f'<p><b></b> {html.escape(q["e"])}</p><p class="repasa">'
            f'Repasa el apartado {q["a"]} del libro.</p></div></section>')
    n = len(datos["preguntas"])
    cuerpo = (f'<div class="marca">COMPRUÉBALO · {r["codigo"].upper()}'
              f'</div><h1>{html.escape(datos["titulo"])}</h1>'
              '<div class="raya"></div><p>Elige una respuesta en cada '
              'pregunta. Verás al momento si es correcta, por qué y qué '
              'apartado repasar.</p>'
              f'<div id="marcador">Aciertos: <span id="ok">0</span> de '
              f'<span id="hechas">0</span> respondidas ({n} preguntas)'
              '</div>' + "".join(bloques))
    guion = """<script>
let ok=0,hechas=0;
document.querySelectorAll('.pregunta').forEach(s=>{
 const bs=s.querySelectorAll('button.op');
 bs.forEach(b=>b.addEventListener('click',()=>{
  const bien=b.dataset.ok==='1';
  bs.forEach(x=>{x.disabled=true;if(x.dataset.ok==='1')x.classList.add('bien');});
  if(!bien)b.classList.add('mal');
  const e=s.querySelector('.expl');e.style.display='block';
  e.querySelector('b').textContent=bien?'Correcto.':'No es correcta.';
  hechas++;if(bien)ok++;
  document.getElementById('ok').textContent=ok;
  document.getElementById('hechas').textContent=hechas;
 }));
});
</script>"""
    return pagina(datos["titulo"], cuerpo, guion)


def redirige(destino, titulo):
    cuerpo = (f'<div class="marca">EJECUTA</div><h1>{html.escape(titulo)}'
              '</h1><div class="raya"></div><p>Abriendo el cuaderno en '
              'JupyterLite… Si no se abre solo, '
              f'<a href="{html.escape(destino)}">pulsa aquí</a>.</p>')
    meta = f'<meta http-equiv="refresh" content="0; url={destino}">'
    return pagina(titulo, cuerpo).replace("<title>", meta + "<title>", 1)


def portada(rs):
    items = "".join(
        f'<li><a href="{r["codigo"]}/">{r["codigo"].upper()} · '
        f'{html.escape(r["titulo"])}</a> ({r["tipo"].lower()})</li>'
        for r in rs)
    cuerpo = ('<div class="marca">IFCD47</div><h1>Programación con SQL y '
              'bases de datos relacionales</h1><div class="raya"></div>'
              '<p>Recursos interactivos de la especialidad: cuadernos que '
              'ejecutan PostgreSQL 19 en el navegador, sin instalar nada, '
              'y tests de autoevaluación.</p>'
              f'<ul>{items}</ul>')
    return pagina("IFCD47 · Recursos", cuerpo)


def construir():
    if SITIO.exists():
        shutil.rmtree(SITIO)
    subprocess.run([sys.executable, "-m", "jupyter", "lite", "build",
                    "--config", str(RAIZ / "jupyter_lite_config.json")],
                   cwd=RAIZ, check=True)
    rs = recursos()
    for r in rs:
        d = SITIO / r["codigo"]
        d.mkdir(parents=True, exist_ok=True)
        if r["tipo"] == "Ejecuta":
            contenido = redirige("../" + r["destino"], r["titulo"])
        else:
            contenido = test(r)
        (d / "index.html").write_text(contenido, encoding="utf-8")
    (SITIO / "index.html").write_text(portada(rs), encoding="utf-8")
    (SITIO / ".nojekyll").write_text("")
    print("sitio en", SITIO)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--sin-lab", action="store_true")
    ap.add_argument("--libro")
    a = ap.parse_args()
    if a.libro:
        bloque_libro(a.libro)
    if not a.sin_lab:
        construir()
