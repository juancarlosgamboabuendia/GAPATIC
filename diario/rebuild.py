#!/usr/bin/env python3
"""Genera la sección "Al día" de GAPATIC desde diario/ediciones/*.json.

Escribe:
  - una página por edición en la raíz: salud-AAAA-MM-DD.html e ia-AAAA-MM-DD.html
  - diario.html (portada de la sección, ediciones del mes actual)
  - el interior de ul.diario-notes en index.html#al-dia (última edición de cada tipo)

Solo se muestran las ediciones del mes actual (America/Lima), igual que
Insights y Oportunidades. Los JSON de meses anteriores se quedan en
diario/ediciones/ como archivo; sus páginas HTML se borran del sitio.

Correrlo dos veces seguidas no debe cambiar nada.
"""
from __future__ import annotations

import html
import json
import re
import sys
from datetime import date, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
EDICIONES = HERE / "ediciones"

MESES = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre")
DIAS = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")

TIPOS = {
    "salud": {
        "nombre": "Salud global",
        "monitor": "Monitor de salud global",
        "lema": "Solo confirmados por fuentes oficiales",
        "hora": "12:00 p. m. (Lima)",
        "metodo": (
            "Reunimos lo que confirmaron fuentes oficiales: OMS (incluidos sus "
            "avisos de brotes, DON), OPS, CDC de EE. UU., ECDC, Africa CDC, "
            "MINSA y CDC-Perú, El Peruano y los ministerios de salud de cada país. "
            "Lo que circula en redes sociales solo entra si una fuente oficial lo "
            "confirma. Cada dato lleva su fuente y su fecha de corte."
        ),
    },
    "ia": {
        "nombre": "Inteligencia artificial",
        "monitor": "Monitor de IA global",
        "lema": "Solo fuentes oficiales o medios serios",
        "hora": "11:00 p. m. (Lima)",
        "metodo": (
            "Reunimos lo que anunciaron las propias empresas en sus blogs, salas "
            "de prensa, changelogs y notas de versión. Un medio serio entra solo "
            "rotulado como medio. Lo que solo se dijo en redes sociales queda en "
            "«No verificado» hasta que una página oficial lo confirme."
        ),
    },
}

ETIQUETAS = {
    "nuevo": "Nuevo",
    "semana": "Esta semana",
    "estado": "Último estado",
    "sin-novedad": "Sin novedad",
}

PROHIBIDO = ("Durero", "San Borja")


def esc(s: str) -> str:
    return html.escape(s, quote=False)


def attr(s: str) -> str:
    return html.escape(s, quote=True)


def fecha_larga(iso: str, con_dia: bool = False) -> str:
    d = date.fromisoformat(iso)
    base = f"{d.day} de {MESES[d.month - 1]}, {d.year}"
    return f"{DIAS[d.weekday()]} {base}" if con_dia else base


def hoy_lima() -> date:
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo("America/Lima")).date()
    except Exception:  # pragma: no cover
        return datetime.utcnow().date()


def cargar() -> list[dict]:
    eds = []
    for p in sorted(EDICIONES.glob("*.json")):
        ed = json.loads(p.read_text(encoding="utf-8"))
        for k in ("tipo", "date", "slug", "title", "excerpt", "corte",
                  "titulares", "secciones", "proxima"):
            if k not in ed:
                raise SystemExit(f"{p.name}: falta el campo «{k}»")
        if ed["tipo"] not in TIPOS:
            raise SystemExit(f"{p.name}: tipo desconocido {ed['tipo']!r}")
        date.fromisoformat(ed["date"])
        esperado = f"{ed['tipo']}-{ed['date']}.html"
        if ed["slug"] != esperado:
            raise SystemExit(f"{p.name}: slug debe ser {esperado}")
        for sec in ed["secciones"]:
            for it in sec["items"]:
                if it.get("etiqueta") not in ETIQUETAS:
                    raise SystemExit(f"{p.name}: etiqueta inválida {it.get('etiqueta')!r}")
                if not it.get("fuentes"):
                    raise SystemExit(f"{p.name}: item sin fuente: {it['texto'][:60]}")
                for f in it["fuentes"]:
                    if not f.get("url", "").startswith("https://"):
                        raise SystemExit(f"{p.name}: fuente sin https: {f}")
                    if f.get("tipo") not in ("oficial", "medio"):
                        raise SystemExit(f"{p.name}: fuente sin tipo oficial/medio: {f}")
        texto = json.dumps(ed, ensure_ascii=False)
        for palabra in PROHIBIDO:
            if palabra in texto:
                raise SystemExit(f"{p.name}: contiene texto prohibido ({palabra})")
        eds.append(ed)
    if not eds:
        raise SystemExit("No hay ediciones en diario/ediciones/.")
    eds.sort(key=lambda e: (e["date"], e["tipo"]), reverse=True)
    return eds


# --- piezas compartidas -----------------------------------------------------

def head(title: str, desc: str, og_type: str = "article") -> str:
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="dark">
  <title>{esc(title)}</title>
  <meta name="description" content="{attr(desc)}">
  <meta name="theme-color" content="#05070B">
  <meta property="og:title" content="{attr(title)}">
  <meta property="og:description" content="{attr(desc)}">
  <meta property="og:type" content="{og_type}">
  <meta property="og:locale" content="es_PE">
  <link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
  <link rel="icon" href="assets/favicon.png" type="image/png">
  <link rel="apple-touch-icon" href="assets/apple-touch.png">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:ital,wght@0,400;0,500;0,600;1,400&amp;family=Syne:wght@500;600;700;800&amp;display=swap" rel="stylesheet">
  <link rel="stylesheet" href="styles.css">
</head>
<body>
  <a class="skip" href="#contenido">Saltar al contenido</a>
"""


def header(actual: bool) -> str:
    cur = ' aria-current="page"' if actual else ""
    return f"""
  <header class="site-header">
    <div class="wrap header-inner">
      <a class="brand" href="index.html#inicio" aria-label="GAPATIC, inicio">
        <span class="brand-plate" aria-hidden="true">
          <img src="assets/logo-nav.png" width="640" height="382" alt="">
        </span>
        <span class="brand-word">GAPATIC</span>
      </a>

      <button class="nav-toggle" type="button" aria-expanded="false" aria-controls="nav-panel" aria-label="Abrir menú">
        <span class="nav-toggle-bars" aria-hidden="true"></span>
      </button>

      <div class="nav-panel" id="nav-panel">
        <nav class="site-nav" aria-label="Principal">
          <ul>
            <li><a href="servicios.html">Soluciones</a></li>
            <li><a href="proyectos.html">Oportunidades</a></li>
            <li><a href="blog.html">Insights</a></li>
            <li><a href="diario.html"{cur}>Al día</a></li>
            <li><a href="nosotros.html">Nosotros</a></li>
          </ul>
        </nav>
        <a class="btn btn-cyan btn-nav" href="contacto.html">Hablemos</a>
      </div>
    </div>
  </header>
"""


FOOTER = """  <footer class="site-footer">
    <div class="wrap footer-inner">
      <nav class="footer-nav" aria-label="Pie de página">
        <a href="nosotros.html">Nosotros</a>
        <a href="servicios.html">Servicios</a>
        <a href="proyectos.html">Oportunidades</a>
        <a href="blog.html">Insights</a>
        <a href="diario.html">Al día</a>
        <a href="privacidad.html">Privacidad</a>
      </nav>
      <p>© 2026 GAPATIC · Lima, Perú · <a href="mailto:juancarlosgamboabuendia@gapatic.com">juancarlosgamboabuendia@gapatic.com</a> · <a href="tel:+51987205777">+51 987 205 777</a></p>
    </div>
  </footer>
  <script src="site.js"></script>
</body>
</html>
"""


def fuentes_html(fuentes: list[dict]) -> str:
    partes = []
    for f in fuentes:
        rot = "" if f["tipo"] == "oficial" else " <span class=\"diario-medio\">medio</span>"
        partes.append(
            f'<a href="{attr(f["url"])}" rel="noopener" target="_blank">{esc(f["nombre"])}</a>{rot}'
        )
    return " · ".join(partes)


# --- página de una edición --------------------------------------------------

def pagina_edicion(ed: dict, anterior: dict | None) -> str:
    t = TIPOS[ed["tipo"]]
    titulo_pag = f"{t['monitor']} · {fecha_larga(ed['date'])} — GAPATIC Al día"
    out = [head(titulo_pag, ed["excerpt"]), header(True), '  <main id="contenido">\n']
    out.append(f"""    <article class="article-shell diario-edicion diario-{ed['tipo']}">
      <div class="wrap">
        <header class="article-head reveal">
          <p class="article-meta"><span class="cat">Al día · {esc(t['nombre'])}</span><span>Edición del {esc(fecha_larga(ed['date'], True))}</span><span>{esc(ed['corte'])}</span></p>
          <p class="diario-lema">{esc(t['monitor'])} · {esc(t['lema'])}</p>
          <h1>{esc(ed['title'])}</h1>
          <p class="article-excerpt">{esc(ed['excerpt'])}</p>
        </header>
        <div class="article-body prose reveal">
          <section class="diario-titulares" aria-label="Titulares">
            <h2>Titulares</h2>
            <p>{esc(ed['titulares'])}</p>
          </section>
""")
    for n, sec in enumerate(ed["secciones"], start=1):
        num = f'<span class="diario-num">{n:02d}</span> ' if ed["tipo"] == "ia" else ""
        out.append(f'          <section class="diario-seccion">\n            <h2>{num}{esc(sec["titulo"])}</h2>\n')
        if sec.get("nota"):
            out.append(f'            <p class="diario-nota">{esc(sec["nota"])}</p>\n')
        out.append('            <ul class="diario-items">\n')
        for it in sec["items"]:
            etq = it["etiqueta"]
            fecha = f'<span class="diario-fecha">{esc(it["fecha"])}</span>' if it.get("fecha") else ""
            out.append(
                f'              <li class="diario-item">\n'
                f'                <p class="diario-item-meta"><span class="diario-tag tag-{etq}">{ETIQUETAS[etq]}</span>{fecha}</p>\n'
                f'                <p>{esc(it["texto"])}</p>\n'
                f'                <p class="diario-fuente">Fuente: {fuentes_html(it["fuentes"])}</p>\n'
                f'              </li>\n'
            )
        out.append("            </ul>\n          </section>\n")
    if ed.get("no_verificado"):
        out.append('          <section class="diario-seccion diario-pendiente">\n            <h2>No verificado todavía</h2>\n            <ul>\n')
        for x in ed["no_verificado"]:
            out.append(f"              <li>{esc(x)}</li>\n")
        out.append("            </ul>\n          </section>\n")
    out.append(f"""          <section class="diario-metodo">
            <h2>Cómo hacemos esta edición</h2>
            <p>{esc(t['metodo'])} Es un resumen informativo de GAPATIC; no reemplaza las indicaciones de las autoridades ni de las propias empresas.</p>
            <p><strong>Próxima edición:</strong> {esc(ed['proxima'])}</p>
          </section>
        </div>
        <aside class="article-aside reveal">
          <div>
            <h4>En el sitio</h4>
            <div class="related-list">
              <a href="diario.html">Todas las ediciones de Al día</a>
""")
    if anterior:
        out.append(f'              <a href="{attr(anterior["slug"])}">Edición anterior: {esc(fecha_larga(anterior["date"]))}</a>\n')
    out.append("""              <a href="blog.html">Insights</a>
            </div>
          </div>
          <p><a class="back-link" href="diario.html">← Volver a Al día</a></p>
        </aside>
      </div>
    </article>
  </main>
""")
    out.append(FOOTER)
    return "".join(out)


# --- portada de la sección --------------------------------------------------

def tarjeta(ed: dict) -> str:
    t = TIPOS[ed["tipo"]]
    return f"""            <a class="blog-card diario-card reveal" href="{attr(ed['slug'])}">
              <div class="blog-card-body">
                <p class="blog-card-meta"><span class="cat">{esc(t['nombre'])}</span><span>{esc(fecha_larga(ed['date'], True))}</span></p>
                <h3>{esc(ed['title'])}</h3>
                <p>{esc(ed['excerpt'])}</p>
                <span class="more-link">Leer la edición</span>
              </div>
            </a>
"""


def pagina_hub(eds: list[dict]) -> str:
    desc = ("Dos ediciones diarias de GAPATIC: salud global, solo con datos confirmados "
            "por fuentes oficiales, e inteligencia artificial, con lo que anunciaron las empresas.")
    out = [head("Al día: salud global e IA — GAPATIC", desc, "website"), header(True),
           '  <main id="contenido">\n']
    out.append("""    <section class="page-hero">
      <div class="wrap">
        <p class="kicker"><span>04</span> Al día</p>
        <h1 class="reveal">Al día: salud global e inteligencia artificial, con la fuente de cada dato.</h1>
        <p class="lead reveal">Dos ediciones diarias. Salud global, al mediodía: solo lo que confirman la OMS, la OPS, el MINSA y otras fuentes oficiales. Inteligencia artificial, por la noche: lo que anunciaron las propias empresas, con cada enlace a la vista.</p>
      </div>
    </section>
""")
    for tipo in ("salud", "ia"):
        t = TIPOS[tipo]
        lista = [e for e in eds if e["tipo"] == tipo]
        out.append(f"""
    <section class="page-section diario-columna" id="{tipo}">
      <div class="wrap">
        <header class="section-head">
          <p class="kicker">{esc(t['monitor'])} · {esc(t['hora'])}</p>
          <h2>{esc(t['lema'])}.</h2>
        </header>
        <div class="blog-grid diario-grid diario-grid-{tipo}">
""")
        if lista:
            out.extend(tarjeta(e) for e in lista)
        else:
            out.append('          <p class="diario-vacio">Todavía no hay ediciones este mes.</p>\n')
        out.append("        </div>\n      </div>\n    </section>\n")
    out.append("  </main>\n\n")
    out.append(FOOTER)
    return "".join(out)


def notas_portada(eds: list[dict]) -> str:
    chunks = ["\n"]
    for i, tipo in enumerate(("salud", "ia"), start=1):
        ed = next((e for e in eds if e["tipo"] == tipo), None)
        if not ed:
            continue
        t = TIPOS[tipo]
        chunks.append(f"""          <li>
            <a class="note reveal" href="{attr(ed['slug'])}">
              <p class="note-id">{esc(t['nombre'])} · {esc(fecha_larga(ed['date']))}</p>
              <h3>{esc(ed['title'])}</h3>
              <p>{esc(ed['excerpt'])}</p>
              <p class="note-kind">{esc(t['lema'])}</p>
              <span class="more-link">Leer</span>
            </a>
          </li>
""")
    chunks.append("        ")
    return "".join(chunks)


def reemplazar_ul(doc: str, apertura: str, nuevo: str) -> str:
    i = doc.find(apertura)
    if i < 0:
        raise SystemExit(f"No se encontró {apertura} en index.html")
    ini = i + len(apertura)
    fin = doc.find("</ul>", ini)
    # la lista no tiene ul anidados
    return doc[:ini] + nuevo + doc[fin:]


def main() -> int:
    eds = cargar()
    mes = hoy_lima().strftime("%Y-%m")
    visibles = [e for e in eds if e["date"].startswith(mes)]
    # borrar páginas de meses anteriores
    for p in ROOT.glob("*.html"):
        m = re.fullmatch(r"(salud|ia)-(\d{4}-\d{2})-\d{2}\.html", p.name)
        if m and m.group(2) != mes:
            p.unlink()
    if not visibles:
        raise SystemExit(f"No hay ediciones de {mes}.")

    for tipo in TIPOS:
        lista = [e for e in visibles if e["tipo"] == tipo]
        for idx, ed in enumerate(lista):
            anterior = lista[idx + 1] if idx + 1 < len(lista) else None
            (ROOT / ed["slug"]).write_text(pagina_edicion(ed, anterior), encoding="utf-8")

    (ROOT / "diario.html").write_text(pagina_hub(visibles), encoding="utf-8")

    index_path = ROOT / "index.html"
    index = index_path.read_text(encoding="utf-8")
    index = reemplazar_ul(index, '<ul class="notes diario-notes" role="list">', notas_portada(visibles))
    index_path.write_text(index, encoding="utf-8")

    # comprobar enlaces internos de las páginas generadas
    faltan = []
    for p in [ROOT / "diario.html"] + [ROOT / e["slug"] for e in visibles]:
        for href in re.findall(r'href="([^"#:]+\.html)', p.read_text(encoding="utf-8")):
            if not (ROOT / href).is_file():
                faltan.append(f"{p.name} → {href}")
    if faltan:
        raise SystemExit("Enlaces rotos:\n  " + "\n  ".join(faltan))
    print(f"OK: {len(visibles)} ediciones de {mes} → páginas, diario.html y portada")
    return 0


if __name__ == "__main__":
    sys.exit(main())
