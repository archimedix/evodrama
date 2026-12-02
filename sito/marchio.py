"""Disegna il marchio di EvoDrama: le iniziali in Grenze Gotisch dentro un quadrilobo gotico.

Le lettere sono ricavate dai contorni del carattere, così il marchio non ha bisogno del font e
funziona come favicon, nella barra del sito e nel volume. Scrive:

  docs/assets/img/marchio.svg       a colori (favicon, volume)
  docs/assets/img/marchio-180.png   icona per la schermata Home dei telefoni (serve WeasyPrint)
  docs/assets/img/condivisione.png  anteprima dei link sui social e nelle chat (1200×630)
  libro/img/marchio.svg             a un colore, nel rosso del volume

    .venv/bin/python sito/marchio.py
"""
import math
import subprocess
import sys
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
FONT = ROOT / "docs/assets/fonts/grenze-gotisch-latin-wght-normal.woff2"

NOTTE, BLU, ORO, ORO_CHIARO, MINIO = "#0d1848", "#1d3284", "#c9982b", "#f0d07a", "#cb3a24"
RUBRICA = "#9a2a17"  # --rubrica di libro/style.css


def lettere(testo, peso=800, altezza=40.0, cx=0.0, base=0.0, spazio=0.0):
    """Tracciato SVG del testo, centrato in cx, con le maiuscole alte `altezza`."""
    f = TTFont(FONT)
    instantiateVariableFont(f, {"wght": peso}, inplace=True)
    gs, cmap, hmtx = f.getGlyphSet(), f.getBestCmap(), f["hmtx"]
    s = altezza / f["OS/2"].sCapHeight
    nomi = [cmap[ord(c)] for c in testo]
    larghezza = sum(hmtx[n][0] for n in nomi) * s + spazio * (len(nomi) - 1)
    x = cx - larghezza / 2
    pen = SVGPathPen(gs, ntos=lambda v: f"{v:.2f}".rstrip("0").rstrip("."))
    for n in nomi:
        gs[n].draw(TransformPen(pen, (s, 0, 0, -s, x, base)))
        x += hmtx[n][0] * s + spazio
    return pen.getCommands()


def quadrilobo(d, r):
    """Quattro lobi di raggio r con il centro a distanza d dal centro: contorno in senso orario."""
    t = math.sqrt((r * r - d * d / 2) / 2)
    c = d / 2 + t  # punte tra un lobo e l'altro, sulle diagonali
    punte = [(c, -c), (c, c), (-c, c), (-c, -c)]
    grande = 1 if d > c else 0  # il lobo supera la mezza circonferenza se il centro sta oltre le punte
    p = f"M{-c:.2f} {-c:.2f}"
    for x, y in punte:
        p += f"A{r} {r} 0 {grande} 1 {x:.2f} {y:.2f}"
    return p + "Z"


# lettere un po' sotto il centro ottico: la cima del quadrilobo pesa più della base
SIGLA = dict(testo="ED", peso=880, altezza=34.0, cx=0.6, base=17.0, spazio=-1.6)

FONDO = quadrilobo(24, 23.5)        # campo blu, ingombro ±47.5
FILO = quadrilobo(24, 20.2)         # filo d'oro interno
SIGLA_D = lettere(**SIGLA)


def svg_colori(fondo_quadrato=False):
    quadro = f'<rect x="-50" y="-50" width="100" height="100" fill="{NOTTE}"/>' if fondo_quadrato else ""
    scala = ' transform="scale(.82)"' if fondo_quadrato else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-50 -50 100 100">{quadro}'
            f'<g{scala}><defs><radialGradient id="marchio-luce" cx="30%" cy="22%" r="85%">'
            f'<stop offset="0" stop-color="{BLU}"/><stop offset="1" stop-color="{NOTTE}"/></radialGradient></defs>'
            f'<path d="{FONDO}" fill="url(#marchio-luce)" stroke="{MINIO}" stroke-width="1.6"/>'
            f'<path d="{FILO}" fill="none" stroke="{ORO}" stroke-width="1.3"/>'
            f'<path d="{SIGLA_D}" fill="{ORO_CHIARO}"/></g></svg>\n')


def svg_inchiostro(colore):
    """Versione a un colore per la pagina stampata: contorni e lettere a inchiostro, senza fondo."""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-50 -50 100 100">'
            f'<path d="{FONDO}" fill="none" stroke="{colore}" stroke-width="2.2"/>'
            f'<path d="{FILO}" fill="none" stroke="{colore}" stroke-width="1"/>'
            f'<path d="{SIGLA_D}" fill="{colore}"/></svg>\n')


def png(svg, out, lato):
    """Rasterizza con WeasyPrint (PDF) e pdftoppm."""
    from weasyprint import HTML
    tmp = out.with_suffix(".pdf")
    HTML(string=f'<style>@page{{size:{lato}px {lato}px;margin:0}}body{{margin:0}}'
                f'svg{{display:block;width:{lato}px;height:{lato}px}}</style>{svg}').write_pdf(tmp)
    subprocess.run(["pdftoppm", "-png", "-singlefile", "-r", "72", "-scale-to", str(lato),
                    tmp, out.with_suffix("")], check=True)
    tmp.unlink()


def condivisione(out):
    """Immagine per le anteprime dei link (1200×630): marchio, nome e sottotitolo."""
    from weasyprint import HTML
    f = (ROOT / "docs/assets/fonts").as_uri()
    pagina = f"""<style>
@font-face {{ font-family: G; src: url({f}/grenze-gotisch-latin-wght-normal.woff2); font-weight: 100 900; }}
@font-face {{ font-family: S; src: url({f}/alegreya-sans-sc-latin-500-normal.woff2); }}
@page {{ size: 1200px 630px; margin: 0 }}
body {{ margin: 0; width: 1200px; height: 630px; display: flex; align-items: center; gap: 56px; padding: 0 90px;
  box-sizing: border-box; color: {ORO_CHIARO};
  background: {NOTTE} radial-gradient(1300px 900px at 900px -100px, #2c4bb0 0%, #22398f 30%, {BLU} 50%, #142463 75%, {NOTTE} 100%) no-repeat; }}
.m {{ width: 300px; height: 300px; flex: none }} .m svg {{ width: 300px; height: 300px }}
h1 {{ font: 800 150px/0.9 G; margin: 0 0 22px }}
p {{ font: 500 31px/1.3 S; letter-spacing: .12em; margin: 0; color: #f4ecd9 }}
p.u {{ margin-top: 26px; font-size: 26px; color: {ORO_CHIARO} }}
</style><div class="m">{svg_colori()}</div><div><h1>EvoDrama</h1>
<p>Centro Studi sul Teatro<br>Medioevale e Rinascimentale</p><p class="u">1975 – 2015 · evodrama.net</p></div>"""
    tmp = out.with_suffix(".pdf")
    HTML(string=pagina, base_url=str(ROOT)).write_pdf(tmp)
    subprocess.run(["pdftoppm", "-png", "-singlefile", "-r", "72", "-scale-to-x", "1200", "-scale-to-y", "630",
                    tmp, out.with_suffix("")], check=True)
    tmp.unlink()


if __name__ == "__main__":
    img = ROOT / "docs/assets/img"
    (img / "marchio.svg").write_text(svg_colori(), encoding="utf-8")
    (ROOT / "libro/img/marchio.svg").write_text(svg_inchiostro(RUBRICA), encoding="utf-8")
    if "--senza-png" not in sys.argv:
        png(svg_colori(fondo_quadrato=True), img / "marchio-180.png", 180)
        condivisione(img / "condivisione.png")
    print("marchio.svg, marchio-180.png e condivisione.png scritti")
