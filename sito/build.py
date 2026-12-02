#!/usr/bin/env python3
"""Genera il microsito EvoDrama: pagine statiche navigabili, da desktop e da telefono.

Legge il sito originale (../docs/source) con le funzioni di ../libro/build.py e scrive
le pagine HTML in ../docs. Stile e script stanno in ../docs/assets e si modificano a mano.

Uso:
    python build.py
"""
import hashlib
import html
import importlib.util
import json
import re
from pathlib import Path

from bs4 import BeautifulSoup, Tag

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "docs"                    # la cartella pubblicata da GitHub Pages
_spec = importlib.util.spec_from_file_location("libro_build", HERE.parent / "libro" / "build.py")
L = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(L)

E = html.escape

# Trattini facoltativi seguiti da uno spazio: nel sito originale spezzano una parola in due.
_pulisci = L.clean_text
L.clean_text = lambda s: _pulisci(re.sub("\u00ad\\s+", "", s))
PDF = OUT / "EvoDrama.pdf"                   # lo scrive libro/build.py --pdf
SITO = "https://evodrama.archimedix.net/"   # indirizzo pubblico (docs/CNAME)
GIORNO_BUILD = "2026-12-02"                  # data per la sitemap: aggiornala quando cambiano i contenuti
PAGINE = []                                  # percorsi scritti, per la sitemap

# Impronta di stile e script: cambia quando cambiano, così il browser non usa copie vecchie.
VER = hashlib.md5((OUT / "assets" / "sito.css").read_bytes()
                  + (OUT / "assets" / "sito.js").read_bytes()).hexdigest()[:8]

# La dedica del volume (libro/build.py) compare come biglietto nella pagina iniziale.
# Metti False per pubblicare il sito senza.
DEDICA_IN_HOME = False

# --------------------------------------------------------------------------- dati strutturati
CENTRO = {
    "@type": "Organization", "@id": SITO + "#centro",
    "name": "Centro Studi sul Teatro Medioevale e Rinascimentale",
    "alternateName": ["Centro Studi sul Teatro Medievale e Rinascimentale", "EvoDrama", "evodrama.net"],
    "foundingDate": "1975", "foundingLocation": {"@type": "Place", "name": "Viterbo"},
    "founder": {"@type": "Person", "name": "Federico Doglio"},
    "url": SITO, "logo": SITO + "assets/img/marchio-180.png",
}
SITO_WEB = {
    "@type": "WebSite", "@id": SITO + "#sito", "url": SITO, "name": "EvoDrama",
    "alternateName": ["evodrama.net", "Archivio di evodrama.net"], "inLanguage": "it",
    "description": "L’archivio di evodrama.net, il sito del Centro Studi sul Teatro Medioevale e Rinascimentale.",
    "publisher": {"@id": SITO + "#centro"},
}


def data_iso(anno, giorno):
    if not giorno["num"] or giorno["mese"] not in MESI:
        return ""
    return f"{anno}-{MESI.index(giorno['mese']) + 1:02d}-{int(giorno['num']):02d}"


def evento(k):
    """Il convegno come Event di schema.org, con le date ricavate dal programma."""
    date = sorted(d for d in (data_iso(k["anno"], g) for g in k["giorni"]) if d)
    if not date:
        return None
    luogo = {"@type": "Place", "name": k["luogo"]["sede"] or k["citta"],
             "address": {"@type": "PostalAddress", "addressLocality": k["citta"], "addressCountry": "IT"}}
    return {"@type": "Event", "name": f'{k["tema"]} ({k["numero"]})', "startDate": date[0], "endDate": date[-1],
            "eventStatus": "https://schema.org/EventScheduled",
            "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
            "location": luogo, "organizer": {"@id": SITO + "#centro"}, "inLanguage": "it",
            "url": f'{SITO}convegni/{k["anno"]}.html',
            "description": f'{k["numero"]} del Centro Studi sul Teatro Medioevale e Rinascimentale, '
                           f'{k["luogo"]["testo"]}.'}


# --------------------------------------------------------------------------- utilità
COLORE_CITTA = {"Viterbo": "minio", "Roma": "lapis", "Vicenza": "porpora", "Anagni": "verderame"}
MESI = ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto",
        "settembre", "ottobre", "novembre", "dicembre"]
GIORNI = {"luned": "Lunedì", "marted": "Martedì", "mercoled": "Mercoledì", "gioved": "Giovedì",
          "venerd": "Venerdì", "sabato": "Sabato", "domenica": "Domenica"}


def norm(s):
    return re.sub(r"\s+", " ", s.replace("\xa0", " ")).strip()


def mesi_minuscoli(s):
    return re.sub(r"\b(" + "|".join(m.capitalize() for m in MESI) + r")\b",
                  lambda m: m.group(1).lower(), s)


def slug(key):
    return re.sub(r"[^a-z0-9]+", "-", key).strip("-")


def nome_naturale(label):
    """'Costa Giovangigli, Orazio' -> 'Orazio Costa Giovangigli'."""
    parti = label.split(", ")
    if len(parti) == 1:
        return label
    return " ".join([parti[1], parti[0]] + parti[2:])


def figli(node):
    return [e for e in node.children if isinstance(e, Tag)]


def html_di(elems):
    return "\n".join(str(e) for e in elems)


# --------------------------------------------------------------------------- convegni
def appiattisci(c):
    """Toglie i <p> rimasti aperti che contengono altri blocchi (succede nel 1995 e nel 2007)."""
    while True:
        for p in c.find_all("p"):
            if p.find(["p", "h3", "h4", "ul", "ol", "div", "table"]):
                p.unwrap()
                break
        else:
            return


def spezza_br(p):
    """Un paragrafo con righe separate da <br> diventa un paragrafo per riga."""
    s = L.inner(p)
    if "<br" not in s:
        return
    out, aperti = [], []
    for seg in re.split(r"<br\s*/?>", s):
        pre = "".join(f"<{t}>" for t in aperti)
        for m in re.finditer(r"<(/?)(strong|em)>", seg):
            if m.group(1):
                if aperti and aperti[-1] == m.group(2):
                    aperti.pop()
            else:
                aperti.append(m.group(2))
        out.append(pre + seg + "".join(f"</{t}>" for t in reversed(aperti)))
    for x in out:
        nuovo = BeautifulSoup(f"<p>{x}</p>", "html.parser").p
        for vuoto in nuovo.find_all(["strong", "em"]):
            if not vuoto.get_text(strip=True):
                vuoto.decompose()
        if nuovo.get_text(strip=True):
            p.insert_before(nuovo)
    p.decompose()


def segna_ore(c):
    """Orari scritti in minuscolo o con il grassetto spezzato, che il libro non riconosce."""
    for p in c.find_all("p"):
        if p.get("class"):
            continue
        txt = norm(p.get_text(""))
        if re.match(r"(?i)^ore\s*\d", txt) and len(txt) < 90:
            p["class"] = "ore"


def leggi_ora(p):
    txt = norm(p.get_text(""))
    m = re.match(r"(?i)^ore\s*(\d{1,2})(?:\s*[.,:]\s*(\d{2}))?\s*[-–:,.]?\s*(.*)$", txt)
    if not m:
        return "", txt
    return f"{int(m.group(1))}.{m.group(2) or '00'}", m.group(3).strip(" .")


def leggi_giorno(txt):
    txt = re.sub(r"\b3[dD]\b", "30", norm(txt))
    m = re.match(r"(?i)^([a-zàèéìí]+)['’]?\s*,?\s*(?:il\s+)?(\d{1,2})\s*[°º]?\s+([a-zà-ü]+)\s*(.*)$", txt)
    if not m:
        return {"dow": txt.capitalize(), "num": "", "mese": "", "extra": ""}
    dow = next((v for k, v in GIORNI.items() if m.group(1).lower().startswith(k)), m.group(1).capitalize())
    return {"dow": dow, "num": str(int(m.group(2))), "mese": m.group(3).lower(),
            "extra": re.sub(r"^(19|20)\d\d\b\s*", "", m.group(4)).strip(" .()")}


def rendi_relatore(p, anno, root, interventi):
    """<p class=rel> con i nomi in <span class=nome> -> scheda dell'intervento."""
    spans = p.find_all("span", class_="nome")
    if not spans:
        return f'<p>{L.inner(p)}</p>'
    coda, n = [], spans[-1].next_sibling
    while n is not None:
        coda.append(n)
        n = n.next_sibling
    coda = "".join(str(x) for x in coda)
    m = re.match(r"^\s*(?:\(([^)]*)\))?\s*[,.:;–-]?\s*", coda)
    aff, titolo = m.group(1), coda[m.end():].strip()
    chi = []
    for s in spans:
        label, key = L.name_key(norm(s.get_text()))
        interventi.setdefault(key, []).append((anno, titolo))
        chi.append(f'<a href="{root}relatori.html#p-{slug(key)}">{E(nome_naturale(label))}</a>')
    aff_html = f' <span class="aff">{E(norm(aff))}</span>' if aff else ""
    cosa = f'<p class="cosa">{titolo}</p>' if titolo else ""
    return f'<div class="rel"><p class="chi">{" · ".join(chi)}{aff_html}</p>{cosa}</div>'


def rendi_voce(e, anno, root, interventi):
    cls = e.get("class")
    cls = cls if isinstance(cls, str) else " ".join(cls or [])
    if cls == "rel":
        return rendi_relatore(e, anno, root, interventi)
    if cls == "sezione":
        return f'<p class="sezione">{E(norm(e.get_text(" ")))}</p>'
    if cls == "c":
        return f'<p class="inciso">{L.inner(e)}</p>'
    if e.name in ("h3", "h4"):
        return f'<p class="sezione">{E(norm(e.get_text(" ")))}</p>'
    if e.name == "p":
        return f"<p>{L.inner(e)}</p>"
    return str(e)


# Refusi evidenti nelle date dei programmi: (anno, posizione del giorno) -> numero giusto.
GIORNI_CORRETTI = {(1987, 1): "30", (1988, 1): "1"}


def prepara_convegno(anno, indice, interventi):
    root = "../"
    titolo_post, _, c = L.find_post(L.CONVEGNI[anno])
    L.tidy(c)
    appiattisci(c)
    for p in list(c.find_all("p")):
        if p.get("class") != "c":
            spezza_br(p)
    segna_ore(c)
    L.mark_programma(c, anno, indice)
    els = figli(c)

    def classe(e):
        k = e.get("class")
        return k if isinstance(k, str) else " ".join(k or [])

    i_prog = next((i for i, e in enumerate(els) if e.name == "h3" and classe(e) == "programma"), None)
    if i_prog is None:
        i_prog = next(i for i, e in enumerate(els) if classe(e) == "giorno") - 1

    # dove comincia il testo di presentazione, dopo il programma
    def grassetto_solo(e):
        return bool(e.find("strong")) and norm(e.get_text(" ")) == norm(
            " ".join(b.get_text(" ") for b in e.find_all("strong")))

    marcatori = [i for i, e in enumerate(els) if i > i_prog and e.name == "p" and grassetto_solo(e)
                 and re.match(r"(?i)^(introduzione|presentazione)\s+(del|di)\b", norm(e.get_text(" ")))
                 and len(norm(e.get_text(" "))) < 60]
    saggio_titolo, i_saggio, i_testo = "", len(els), len(els)
    if marcatori:
        i_saggio = marcatori[-1]
        i_testo = i_saggio + 1
        saggio_titolo = norm(els[i_saggio].get_text(" "))
    else:
        ripetuta = next((i for i, e in enumerate(els) if i > i_prog and classe(e) == "c"
                         and any(classe(x) == "giorno" for x in els[i_prog:i])), None)
        ultimo = max((i for i, e in enumerate(els) if classe(e) in ("ore", "rel", "giorno")), default=i_prog)
        lungo = next((i for i, e in enumerate(els) if i > ultimo and e.name == "p"
                      and len(e.get_text()) > 400), None)
        if ripetuta is not None and (lungo is None or ripetuta < lungo):
            i_saggio = ripetuta
            i_testo = next((i for i in range(ripetuta, len(els)) if classe(els[i]) != "c"), len(els))
        elif lungo is not None:
            i_saggio = i_testo = lungo
        if i_saggio < len(els):
            saggio_titolo = "Presentazione"
    saggio_titolo = re.sub(r"(?i)^presentazione", "Presentazione", saggio_titolo)
    saggio_titolo = re.sub(r"(?i)\bprof\.", "prof.", saggio_titolo)
    saggio_titolo = saggio_titolo.replace("FEDERICO DOGLIO", "Federico Doglio")

    # testata: enti promotori, senza il titolo e senza la riga delle date
    testata = []
    for e in els[:i_prog]:
        t = norm(e.get_text(" "))
        if classe(e) != "c" or grassetto_solo(e) or re.search(r"\b(19|20)\d\d\b", t):
            continue
        if re.match(r"(?i)^([ivxl]+°?\s+)?convegno\b", t):
            continue
        testata.append(t)

    giorni, premessa, giorno, fascia = [], [], None, None
    for e in els[i_prog + 1:i_saggio]:
        k = classe(e)
        if e.name == "h4" and k == "giorno":
            giorno = leggi_giorno(e.get_text(" "))
            giorno["fasce"] = []
            giorno["num"] = GIORNI_CORRETTI.get((anno, len(giorni)), giorno["num"])
            giorni.append(giorno)
            fascia = None
            if re.match(r"(?i)^ore\s*\d", giorno["extra"]):          # l'orario è finito nel titolo del giorno
                m = re.match(r"(?i)^ore\s*(\d{1,2})[.,:](\d{2})\s*(.*)$", giorno["extra"])
                if m:
                    fascia = {"ora": f"{int(m.group(1))}.{m.group(2)}", "dove": m.group(3), "voci": []}
                    giorno["fasce"].append(fascia)
                    giorno["extra"] = ""
            continue
        if giorno is None:
            premessa.append(rendi_voce(e, anno, root, interventi))
            continue
        if k == "ore":
            ora, dove = leggi_ora(e)
            fascia = {"ora": ora, "dove": dove, "voci": []}
            giorno["fasce"].append(fascia)
            continue
        if fascia is None:
            fascia = {"ora": "", "dove": "", "voci": []}
            giorno["fasce"].append(fascia)
        fascia["voci"].append(rendi_voce(e, anno, root, interventi))

    saggio = []
    for e in els[i_testo:]:
        if e.name == "p":
            saggio.append(f"<p>{L.inner(e)}</p>")
        else:
            saggio.append(str(e))
    if saggio:
        saggio[0] = saggio[0].replace("<p>", '<p class="primo">', 1)

    if anno == 1983:
        numero = "IV Colloquio della SITM"
    else:
        m = re.search(r"\b([IVXL]+)°?\s", titolo_post)
        numero = f"{m.group(1)} Convegno di studi" if m else "Convegno di studi"
    return {"anno": anno, "numero": numero, "testata": testata, "premessa": premessa,
            "giorni": giorni, "saggio_titolo": saggio_titolo, "saggio": "\n".join(saggio)}


def leggi_luogo(luogo):
    luogo = mesi_minuscoli(luogo.replace("((", "("))
    luogo = luogo.replace(" Anagni, 30 ottobre (Sala", " (Sala")       # refuso del 1996
    m = re.match(r"^(Viterbo|Roma|Vicenza|Anagni)\b,?\s*([^()]*?)\s*(?:\((.*?)\))?(\s+ed\s+Anagni.*)?$", luogo)
    if not m:
        return {"citta": "Roma", "date": "", "sede": "", "anche": "", "testo": luogo}
    return {"citta": m.group(1), "date": m.group(2).strip(), "sede": m.group(3) or "",
            "anche": "Anagni" if m.group(4) else "", "testo": luogo}


# --------------------------------------------------------------------------- spettacoli
def leggi_spettacoli():
    _, _, c = L.find_post(38)
    L.tidy(c)
    intro = [str(e) for e in figli(c) if e.name == "p"
             and not norm(e.get_text(" ")).startswith("SPETTACOLI PROMOSSI")]
    lista, anno, gruppo = [], None, ""
    for tr in c.find_all("tr"):
        tds = tr.find_all("td", recursive=False)
        if len(tds) < 2:
            continue
        y = re.match(r"\s*(\d{4})", tds[0].get_text())
        if y:
            anno, gruppo = int(y.group(1)), ""
        if anno is None:
            continue
        pieni = [td for td in tds[1:] if td.get_text(strip=True)]
        if len(pieni) <= 1:                      # riga che intitola un gruppo di spettacoli
            gruppo = norm(tds[1].get_text(" "))
            continue
        cella = tds[1]
        em = cella.find("em")
        if em:
            titolo = norm(em.get_text(" ")).strip(" .,;:")
            em.extract()
            resto = L.inner(cella).strip()
            resto = re.sub(r"^[\s.,;:]+", "", resto)
        else:
            titolo, resto = norm(cella.get_text(" ")), ""
        resto = re.sub(r"\s+([.,;:)])", r"\1", re.sub(r"\(\s+", "(", resto))
        col = [norm(td.get_text(" ")) for td in tds[2:]] + ["", "", ""]
        lista.append({"anno": anno, "gruppo": gruppo, "titolo": titolo, "resto": resto,
                      "regia": col[0], "compagnia": col[1], "prima": col[2]})
    return intro, lista


# --------------------------------------------------------------------------- pubblicazioni
EDITORI = [("Bulzoni", "Bulzoni", "minio"), ("Agnesotti", "Agnesotti", "oro"),
           ("Union Printing", "Union Printing", "lapis"), ("Torre d", "Torre d’Orfeo", "verderame"),
           ("Centro Studi sul Teatro", "Centro Studi", "porpora")]


def leggi_pubblicazioni():
    _, _, c = L.find_post(18)
    L.tidy(c)
    intro, note, dopo = [], [], False
    for e in figli(c):
        if e.name != "p":
            continue
        t = norm(e.get_text(" "))
        if t.startswith("Atti dei Convegni internazionali"):
            dopo = True
            continue
        (note if dopo else intro).append(str(e))
    volumi = []
    for tr in c.find_all("tr"):
        tds = tr.find_all("td", recursive=False)
        if len(tds) < 3:
            continue
        anno = norm(tds[0].get_text())
        if not re.match(r"^\d{4}$", anno):
            continue
        anno = 1983 if anno == "1093" else int(anno)         # refuso del listino originale
        testo = norm(tds[1].get_text(" "))
        m = re.search(r"\.\s+(?=(Atti del|Convegno di|[XVI]+ Convegno|A cura di)\b)", testo)
        if testo.startswith("Atti del IV Colloquio"):
            m = re.search(r"\.\s+(?=Viterbo)", testo)
        titolo, dati = (testo[:m.start()], testo[m.end():]) if m else (testo, "")
        ed = next(((n, col) for chiave, n, col in EDITORI if chiave in testo), ("", "lapis"))
        pm = re.search(r"(\d+)", tds[2].get_text())
        volumi.append({"anno": anno, "titolo": titolo, "dati": dati, "editore": ed[0], "colore": ed[1],
                       "prezzo": int(pm.group(1)) if pm else 0})
    return intro, note, volumi


# --------------------------------------------------------------------------- impaginazione
NAV = [("centro.html", "Il Centro"), ("convegni/index.html", "Convegni"), ("spettacoli.html", "Spettacoli"),
       ("pubblicazioni.html", "Pubblicazioni"), ("relatori.html", "Relatori"),
       ("prosperi.html", "Mario Prosperi"), ("notizie.html", "Notizie")]

STELLA = ('<svg class="stella" viewBox="-12 -12 24 24" aria-hidden="true"><path d="M0-11 2-4.8 7.8-7.8 4.8-2 11 0 '
          '4.8 2 7.8 7.8 2 4.8 0 11-2 4.8-7.8 7.8-4.8 2-11 0-4.8-2-7.8-7.8-2-4.8z"/></svg>')


def pagina(path, titolo, corpo, desc, sezione="", cls="", stile="", dati=(), indicizza=True, root=None):
    root = "../" * path.count("/") if root is None else root
    url = SITO + ("" if path == "index.html" else path)
    if indicizza:
        PAGINE.append(path)
    grafo = [SITO_WEB, CENTRO] + [d for d in dati if d]
    ld = json.dumps({"@context": "https://schema.org", "@graph": grafo}, ensure_ascii=False)
    robots = "" if indicizza else '<meta name="robots" content="noindex">\n'
    canonico = f'<link rel="canonical" href="{url}">' if indicizza else ""
    voci = "".join(
        f'<li><a href="{root}{href}"{" aria-current=\"page\"" if href == sezione else ""}>{nome}</a></li>'
        for href, nome in NAV)
    pdf = (f'<a class="pdf" href="{root}EvoDrama.pdf">Il volume in PDF <span aria-hidden="true">↓</span></a>'
           if PDF.exists() else "")
    stile = f' style="{stile}"' if stile else ""
    doc = f"""<!doctype html>
<html lang="it">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(titolo)}</title>
<meta name="description" content="{E(desc)}">
{robots}{canonico}
<meta property="og:type" content="website">
<meta property="og:site_name" content="EvoDrama">
<meta property="og:locale" content="it_IT">
<meta property="og:title" content="{E(titolo)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITO}assets/img/condivisione.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="EvoDrama, Centro Studi sul Teatro Medioevale e Rinascimentale">
<meta name="twitter:card" content="summary_large_image">
<meta name="msvalidate.01" content="0E0D8283366F74C0F475C59C6F2A19C8">
<script type="application/ld+json">{ld}</script>
<meta name="theme-color" content="#14235e">
<link rel="icon" href="{root}assets/img/marchio.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="{root}assets/img/marchio-180.png">
<link rel="preload" href="{root}assets/fonts/grenze-gotisch-latin-wght-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{root}assets/sito.css?v={VER}">
<script>document.documentElement.className = "js";</script>
</head>
<body class="{cls}"{stile}>
<a class="salta" href="#contenuto">Vai al contenuto</a>
<header class="barra">
  <a class="marchio" href="{root}index.html" aria-label="EvoDrama, pagina iniziale"><img class="sigillo" src="{root}assets/img/marchio.svg" alt="" width="40" height="40"><span>EvoDrama</span></a>
  <input type="checkbox" id="m-check" class="m-check" aria-label="Apri o chiudi il menu">
  <label class="m-btn" for="m-check"><span class="apri">Menu</span><span class="chiudi">Chiudi</span></label>
  <nav class="menu" aria-label="Sezioni del sito"><ul>{voci}</ul></nav>
</header>
<main id="contenuto">
{corpo}
</main>
<footer class="piede">
  <div class="piede-su">
    <p class="piede-marchio"><img class="sigillo" src="{root}assets/img/marchio.svg" alt="" width="80" height="80">EvoDrama</p>
    <p class="piede-motto">Medioevo · Teatro · Ricerca · Spettacolo · Educazione</p>
  </div>
  <div class="piede-griglia">
    <div>
      <h2>Il Centro</h2>
      <p>Centro Studi sul Teatro Medioevale e Rinascimentale, fondato a Viterbo nel 1975
      da Federico Doglio. Trentaquattro convegni internazionali dal 1976 al 2009.</p>
      <p><a href="{root}centro.html#contatti">Contatti del Centro</a></p>
    </div>
    <div>
      <h2>L’archivio</h2>
      <ul>{voci}</ul>
    </div>
    <div>
      <h2>Questo sito</h2>
      <p>Raccoglie in forma nuova i testi di <em>evodrama.net</em>, il sito del Centro curato da
      Tadeusz Lewicki e rimasto in rete fino al 2026. I testi sono quelli del sito originale.</p>
      <p><a href="{root}source/index.html">Il sito originale, com’era</a></p>
      {pdf}
    </div>
  </div>
  <figure class="piede-banner">
    <img src="{root}assets/img/banner.jpg" width="1000" height="125" loading="lazy"
         alt="Il banner del sito originale: «Centro Studi sul Teatro medioevale e rinascimentale» su scene di teatro antico">
    <figcaption>Il banner del sito originale</figcaption>
  </figure>
  <p class="piede-giu">Made with love by archimedix</p>
</footer>
<script src="{root}assets/sito.js?v={VER}" defer></script>
</body>
</html>
"""
    out = OUT / path
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(doc, encoding="utf-8")


def testata(colore, sopra, titolo, sotto="", extra="", quadro=""):
    quadro = f'<div class="quadro q-{quadro}" aria-hidden="true"></div>\n' if quadro else ""
    return (f'<header class="testata t-{colore}{" con-quadro" if quadro else ""}">\n{quadro}<div class="dentro">\n<p class="sopra">{sopra}</p>\n'
            f'<h1>{titolo}</h1>\n{sotto}\n</div>\n{extra}<div class="arcata" aria-hidden="true"></div>\n</header>')


def lettura(ident, lato, colonna, cls="fascia lettura"):
    ident = f' id="{ident}"' if ident else ""
    return (f'<section class="{cls}"{ident}>\n<div class="lato">{lato}</div>\n'
            f'<div class="colonna">{colonna}</div>\n</section>')


def filo(convegni, root, attuale=None, cls="filo"):
    barre = []
    for c in convegni:
        qui = ' class="qui" aria-current="page"' if c["anno"] == attuale else ""
        dec = " dec" if c["anno"] % 10 == 0 else ""
        barre.append(f'<a href="{root}convegni/{c["anno"]}.html" data-c="{c["colore"]}"{qui} '
                     f'title="{c["anno"]} · {c["citta"]}"><span class="a{dec}">{c["anno"]}</span></a>')
    return f'<nav class="{cls}" aria-label="Gli anni dei convegni">{"".join(barre)}</nav>'


def legenda_citta(convegni, filtri=False):
    conta = {}
    for c in convegni:
        conta[c["citta"]] = conta.get(c["citta"], 0) + 1
    if filtri:
        voci = '<button type="button" class="attivo" data-filtro="">Tutte <b>34</b></button>' + "".join(
            f'<button type="button" data-filtro="{k}" data-c="{COLORE_CITTA[k]}"><i></i>{k} <b>{n}</b></button>'
            for k, n in conta.items())
        return f'<div class="legenda filtri" role="group" aria-label="Filtra per città">{voci}</div>'
    voci = "".join(f'<span data-c="{COLORE_CITTA[k]}"><i></i>{k} <b>{n}</b></span>' for k, n in conta.items())
    return f'<div class="legenda">{voci}</div>'


# --------------------------------------------------------------------------- pagine
def pagina_home(convegni, spettacoli, volumi, persone, notizie):
    _, _, c = L.find_post(4)
    L.tidy(c)
    par = [p for p in c.find_all("p")]
    tessere = []
    for k in convegni:
        sp = [s for s in spettacoli if s["anno"] == k["anno"]]
        in_scena = ""
        if sp:
            piu = f' <span class="piu">e altri {len(sp) - 1}</span>' if len(sp) > 1 else ""
            in_scena = f'<p class="scena"><span>In scena</span> <em>{E(sp[0]["titolo"])}</em>{piu}</p>'
        anche = f' <span class="anche">e {k["anche"]}</span>' if k["anche"] else ""
        tessere.append(
            f'<li data-citta="{k["citta"]}" data-c="{k["colore"]}"><a href="convegni/{k["anno"]}.html">'
            f'<p class="quando"><b style="view-transition-name:anno-{k["anno"]}">{k["anno"]}</b>'
            f'<span class="dove"><i></i>{k["citta"]}{anche}</span></p>'
            f'<p class="num">{E(k["numero"])}</p>'
            f'<h3>{E(k["tema"])}</h3>{in_scena}</a></li>')
    ingressi = [
        ("centro.html", "Il Centro", "La storia, il Comitato scientifico, le sedi tra Viterbo, Roma e Anagni"),
        ("convegni/index.html", "I convegni", "Trentaquattro programmi, giorno per giorno, con le presentazioni dei lavori"),
        ("spettacoli.html", "Gli spettacoli", f"{len(spettacoli)} messe in scena, dai «Momenti liturgici del triduo sacro» a «Margherita d’Antiochia»"),
        ("pubblicazioni.html", "Le pubblicazioni", f"Gli atti dei convegni: {len(volumi)} volumi, uno scaffale intero"),
        ("relatori.html", "I relatori", f"{len(persone)} studiosi e i titoli dei loro interventi"),
        ("prosperi.html", "Mario Prosperi", "Drammaturgo e regista (1940 – 2014), nel ricordo di Federico Doglio"),
        ("notizie.html", "Notizie", "Il 2015 del Centro: Orte, il ritorno a Viterbo, i documentari per la RAI"),
    ]
    righe = "".join(
        f'<li><a href="{h}"><span class="n">{L.ROMAN[i]}</span><span class="t">{t}</span>'
        f'<span class="d">{E(d)}</span><span class="f" aria-hidden="true">→</span></a></li>'
        for i, (h, t, d) in enumerate(ingressi, 1))
    ultime = "".join(
        f'<li><a href="notizie.html#{n["id"]}"><time datetime="{n["iso"]}">{n["data"]}</time>'
        f'<span>{E(n["titolo"])}</span></a></li>' for n in reversed(notizie[-4:]))
    pdf = ('<a class="bottone chiaro" href="EvoDrama.pdf">Il volume in PDF</a>' if PDF.exists() else "")
    biglietto = (f'<aside class="biglietto appare" aria-label="Dedica">{STELLA}{L.DEDICA.strip()}</aside>'
                 if DEDICA_IN_HOME else "")
    corpo = f"""
<section class="eroe">
  <div class="fregio" aria-hidden="true"></div>
  <div class="dentro">
    <p class="sopra">Centro Studi sul Teatro Medioevale e Rinascimentale</p>
    <h1><span>Evo</span><span>Drama</span></h1>
    <p class="motto">Ogni anno un convegno internazionale e, accanto, un testo dimenticato
    che torna in scena. L’archivio di <em>evodrama.net</em>.</p>
    <p class="azioni"><a class="bottone" href="#anni">Sfoglia i 34 convegni</a>{pdf}</p>
    <p class="luoghi"><span>Viterbo</span><span>Roma</span><span>Vicenza</span><span>Anagni</span><b>1975 – 2015</b></p>
  </div>
  <div class="arcata" aria-hidden="true"></div>
</section>

<section class="numeri" aria-label="L’archivio in cifre">
  <ul>
    <li><b>34</b><span>convegni<br>internazionali</span></li>
    <li><b>{len(spettacoli)}</b><span>spettacoli<br>messi in scena</span></li>
    <li><b>{len(persone)}</b><span>relatori<br>in programma</span></li>
    <li><b>{len(volumi)}</b><span>volumi<br>di atti</span></li>
    <li><b>4</b><span>città<br>ospiti</span></li>
  </ul>
</section>

<section class="apertura fascia{"" if DEDICA_IN_HOME else " sola"}">
  <div class="testo-apertura appare">
    <p class="occhiello">Il Centro</p>
    <p class="grande">{L.inner(par[0])}</p>
    <p>{L.inner(par[1])}</p>
    <p><a class="freccia" href="centro.html">Storia, persone e luoghi del Centro</a></p>
  </div>
  {biglietto}
</section>

<section class="anni fascia" id="anni">
  <header class="capo">
    <p class="occhiello">1976 – 2009</p>
    <h2>Trentaquattro anni, uno dopo l’altro</h2>
    <p class="sotto">Ogni colore è una città. Dieci anni a Viterbo, poi Roma, una primavera a Vicenza,
    cinque anni ad Anagni e il ritorno a Roma.</p>
  </header>
  {filo(convegni, "")}
  {legenda_citta(convegni, filtri=True)}
  <ol class="tessere">{"".join(tessere)}</ol>
</section>

<section class="ingressi fascia">
  <header class="capo">
    <p class="occhiello">Dentro l’archivio</p>
    <h2>Sette porte</h2>
  </header>
  <ol>{righe}</ol>
</section>

<section class="ultime fascia">
  <header class="capo">
    <p class="occhiello">Notizie dal Centro</p>
    <h2>L’ultimo anno in rete: il 2015</h2>
  </header>
  <ul>{ultime}</ul>
</section>
"""
    pagina("index.html", "EvoDrama, l’archivio di evodrama.net · Centro Studi sul Teatro Medioevale e Rinascimentale", corpo,
           "L’archivio di evodrama.net: i 34 convegni (1976–2009), gli spettacoli, le pubblicazioni e i "
           "relatori del Centro Studi sul Teatro Medioevale e Rinascimentale fondato da Federico Doglio.",
           cls="casa")


def pagina_centro(convegni):
    anni = {c["anno"] for c in convegni}
    _, _, c4 = L.find_post(4)          # già ripulito dalla home
    intro = html_di(e for e in figli(c4) if e.name in ("p", "ul"))
    intro = intro.replace("<p>", '<p class="primo">', 1)

    _, _, c6 = L.find_post(6)
    L.tidy(c6)
    cronaca, prima, dopo = [], [], []
    for p in c6.find_all("p"):
        txt = norm(p.get_text(" "))
        m = re.search(r"\b(19[7-9]\d|200\d)\b", txt)
        y = int(m.group(1)) if m else None
        if y not in anni:
            r = re.search(r"\b([XVI]+) Convegno\b", txt)
            if r and r.group(1) in L.ROMAN:
                n = L.ROMAN.index(r.group(1))
                y = 1975 + n if n <= 7 else 1976 + n
        if y in anni and y != 1975:
            col = next(k["colore"] for k in convegni if k["anno"] == y)
            cronaca.append(f'<li data-c="{col}"><a class="anno" href="convegni/{y}.html">{y}</a>'
                           f'<p>{L.inner(p)}</p></li>')
        else:
            (dopo if cronaca else prima).append(f"<p>{L.inner(p)}</p>")

    _, _, c41 = L.find_post(41)
    L.tidy(c41)
    personaggi = html_di(e for e in figli(c41) if e.name in ("p", "ul"))

    _, _, c44 = L.find_post(44)
    L.tidy(c44)
    contatti = html_di(figli(c44))

    corpo = testata("oro", "Viterbo, 1975", "Il Centro Studi",
                    '<p class="sotto">Ricerca sistematica, interpretazione culturale e verifica scenica '
                    'del teatro del Medioevo e del Rinascimento.</p>', quadro="gelosi-amanti") + f"""
<nav class="sottonav" aria-label="In questa pagina">
  <a href="#chi">Il Centro</a><a href="#storia">Storia</a><a href="#personaggi">Personaggi e luoghi</a><a href="#contatti">Contatti</a>
</nav>
{lettura("chi", '<p class="occhiello">Dal 1975</p><h2>Il Centro</h2>', f'<div class="prosa">{intro}</div>')}
{lettura("storia", '<p class="occhiello">Anno per anno</p><h2>Storia cronologica</h2>',
         f'<div class="prosa">{"".join(prima)}</div><ol class="cronaca">{"".join(cronaca)}</ol>'
         f'<div class="prosa">{"".join(dopo)}</div>')}
{lettura("personaggi", '<p class="occhiello">Comitati e sedi</p><h2>Personaggi e luoghi</h2>',
         f'<div class="prosa">{personaggi}</div>')}
{lettura("contatti", '<p class="occhiello">Scrivere al Centro</p><h2>Contatti</h2>',
         f'<div class="prosa contatti">{contatti}</div>'
         '<p class="nota">Indirizzi e recapiti sono quelli pubblicati sul sito nel 2015.</p>')}
"""
    pagina("centro.html", "Il Centro Studi sul Teatro Medioevale e Rinascimentale · EvoDrama", corpo,
           "Storia, comitato scientifico, sedi e contatti del Centro Studi sul Teatro Medioevale e Rinascimentale.",
           sezione="centro.html")


def pagina_convegni(convegni, spettacoli):
    _, _, c = L.find_post(23)
    L.tidy(c)
    intro = []
    for p in c.find_all("p"):
        t = norm(p.get_text(" "))
        if t == "CONVEGNI" or re.match(r"^(19|20)\d\d\s", t):
            continue
        intro.append(f"<p>{L.inner(p)}</p>")
    blocchi, decennio = [], None
    for k in convegni:
        d = k["anno"] // 10 * 10
        if d != decennio:
            if decennio is not None:
                blocchi.append("</ol>")
            nome = {1970: "Settanta", 1980: "Ottanta", 1990: "Novanta", 2000: "Duemila"}[d]
            blocchi.append(f'<h2 class="decennio"><span>{d} – {d + 9}</span>Anni {nome}</h2><ol class="elenco">')
            decennio = d
        sp = [s for s in spettacoli if s["anno"] == k["anno"]]
        scena = (f'<span class="scena">In scena: <em>{E(sp[0]["titolo"])}</em>'
                 f'{" e altri " + str(len(sp) - 1) if len(sp) > 1 else ""}</span>') if sp else ""
        anche = f' e {k["anche"]}' if k["anche"] else ""
        blocchi.append(
            f'<li data-c="{k["colore"]}"><a href="{k["anno"]}.html">'
            f'<b style="view-transition-name:anno-{k["anno"]}">{k["anno"]}</b>'
            f'<span class="corpo"><span class="num">{E(k["numero"])} · <i></i>{k["citta"]}{anche}</span>'
            f'<span class="tema">{E(k["tema"])}</span>{scena}</span>'
            f'<span class="f" aria-hidden="true">→</span></a></li>')
    blocchi.append("</ol>")
    corpo = testata("minio", "1976 – 2009", "I convegni",
                    '<p class="sotto">Trentatré convegni di studio e un colloquio internazionale: '
                    'un tema all’anno, studiato e poi messo in scena.</p>', quadro="serlio") + f"""
{lettura("", '<p class="occhiello">La formula</p><h2>Un tema, molte discipline</h2>',
         f'<div class="prosa">{"".join(intro)}</div>')}
<section class="fascia">
  {filo(convegni, "../")}
  {legenda_citta(convegni)}
  {"".join(blocchi)}
</section>
"""
    pagina("convegni/index.html", "I convegni internazionali di studi 1976 – 2009 · EvoDrama", corpo,
           "I 34 convegni internazionali del Centro Studi sul Teatro Medioevale e Rinascimentale, anno per anno.",
           sezione="convegni/index.html")


def pagina_convegno(k, convegni, spettacoli, volumi):
    i = convegni.index(k)
    prec = convegni[i - 1] if i else None
    succ = convegni[i + 1] if i + 1 < len(convegni) else None
    sp = [s for s in spettacoli if s["anno"] == k["anno"]]
    vol = next((v for v in volumi if v["anno"] == k["anno"]), None)

    schede = []
    if sp:
        titoli = "".join(
            f'<li><em>{E(s["titolo"])}</em>{" · " + E(s["regia"]) if s["regia"] else ""}</li>' for s in sp)
        schede.append(f'<a class="scheda" href="../spettacoli.html#s{k["anno"]}"><span class="et">'
                      f'{"Gli spettacoli" if len(sp) > 1 else "Lo spettacolo"}</span><ul>{titoli}</ul>'
                      f'<span class="vai">La locandina</span></a>')
    if vol:
        schede.append(f'<a class="scheda" href="../pubblicazioni.html#v{k["anno"]}"><span class="et">Gli atti</span>'
                      f'<ul><li>{E(vol["editore"] or "Volume degli atti")}'
                      f'{", " + E(vol["dati"].rstrip(" ]")[-4:]) if re.search(r"(19|20)\d\d\]?$", vol["dati"]) else ""}'
                      f'</li></ul><span class="vai">Il volume</span></a>')
    if k["relatori"]:
        schede.append(f'<a class="scheda" href="#programma"><span class="et">I relatori</span>'
                      f'<ul><li><b class="cifra">{len(k["relatori"])}</b> interventi in programma</li></ul>'
                      f'<span class="vai">Il programma</span></a>')

    giorni_nav, giorni_html = [], []
    for n, g in enumerate(k["giorni"], 1):
        fasce = []
        for f in g["fasce"]:
            ora = f'<p class="ora">{f["ora"]}</p>' if f["ora"] else '<p class="ora vuota" aria-hidden="true">·</p>'
            dove = f'<p class="dove">{E(f["dove"])}</p>' if f["dove"] else ""
            fasce.append(f'<div class="fascia-ora">{ora}<div class="voci">{dove}{"".join(f["voci"])}</div></div>')
        data = (f'<span class="gnum">{g["num"]}</span><span class="gmese">{g["mese"]}</span>' if g["num"] else "")
        extra = f' <span class="gextra">{E(g["extra"])}</span>' if g["extra"] else ""
        giorni_html.append(f'<section class="giorno" id="g{n}"><h3><span class="gdow">{g["dow"]}</span>'
                           f'{data}{extra}</h3>{"".join(fasce)}</section>')
        etichetta = f'{g["dow"][:3]} {g["num"]}' if g["num"] else g["dow"]
        giorni_nav.append(f'<a href="#g{n}">{etichetta}</a>')
    promotori = (f'<p class="promotori">{" · ".join(E(t) for t in k["testata"])}</p>' if k["testata"] else "")
    premessa = f'<div class="premessa">{"".join(k["premessa"])}</div>' if k["premessa"] else ""
    saggio = ""
    if k["saggio"]:
        giorni_nav.append('<a href="#presentazione">Presentazione</a>')
        saggio = ('<section class="saggio" id="presentazione">' + lettura(
            "", f'<p class="occhiello">In apertura</p><h2>{E(k["saggio_titolo"])}</h2>',
            f'<div class="prosa">{k["saggio"]}</div>', cls="lettura") + '</section>')

    def vicino(c, verso):
        if not c:
            return '<span class="vuoto"></span>'
        return (f'<a class="{verso}" href="{c["anno"]}.html" data-c="{c["colore"]}">'
                f'<span class="et">{"Prima" if verso == "prec" else "Dopo"}</span>'
                f'<b>{c["anno"]}</b><span class="tema">{E(c["tema"])}</span></a>')

    anche = f' e {k["anche"]}' if k["anche"] else ""
    sotto = (f'<p class="sotto">{E(k["luogo"]["testo"])}</p>')
    corpo = f"""
<header class="testata convegno t-{k["colore"]}">
  <div class="dentro">
    <p class="sopra"><a href="index.html">I convegni</a> · {E(k["numero"])} · {k["citta"]}{anche}</p>
    <p class="annone" style="view-transition-name:anno-{k["anno"]}">{k["anno"]}</p>
    <h1>{E(k["tema"])}</h1>
    {sotto}
  </div>
  <div class="arcata" aria-hidden="true"></div>
</header>
{filo(convegni, "../", k["anno"], "filo sotto-testata")}
<section class="fascia schede">{"".join(schede)}</section>
<section class="fascia programma" id="programma">
  <nav class="giorni-nav" aria-label="I giorni del convegno"><p>Programma</p>{"".join(giorni_nav)}</nav>
  <div class="giorni">
    {promotori}{premessa}
    {"".join(giorni_html)}
  </div>
</section>
{saggio}
<nav class="vicini fascia" aria-label="Convegno precedente e successivo">{vicino(prec, "prec")}{vicino(succ, "succ")}</nav>
"""
    pagina(f'convegni/{k["anno"]}.html', f'{k["anno"]} · {k["tema"]} · EvoDrama', corpo,
           f'{k["numero"]} del Centro Studi sul Teatro Medioevale e Rinascimentale: {k["tema"]}. '
           f'{k["luogo"]["testo"]}.', sezione="convegni/index.html", stile=f'--tc: var(--{k["colore"]})',
           dati=[evento(k)])


def pagina_spettacoli(intro, spettacoli, convegni):
    citta_anno = {k["anno"]: k for k in convegni}
    carte = []
    for n, s in enumerate(spettacoli):
        k = citta_anno[s["anno"]]
        m = re.match(r"^(?:Sec\. Programma: )?(Viterbo|Roma|Vicenza|Anagni)", s["prima"])
        col = COLORE_CITTA[m.group(1)] if m else k["colore"]
        primo = not any(x["anno"] == s["anno"] for x in spettacoli[:n])
        ident = f' id="s{s["anno"]}"' if primo else ""
        gruppo = f'<p class="gruppo">{E(s["gruppo"])}</p>' if s["gruppo"] else ""
        resto = f'<p class="resto">{s["resto"]}</p>' if s["resto"] else ""
        crediti = "".join(f"<div><dt>{et}</dt><dd>{E(v)}</dd></div>" for et, v in
                          [("Regia", re.sub(r"^Regia di ", "", s["regia"])), ("In scena", s["compagnia"]),
                           ("Prima", s["prima"])] if v)
        carte.append(
            f'<li class="locandina" data-c="{col}"{ident}><div class="alto"><b>{s["anno"]}</b>'
            f'<a href="convegni/{s["anno"]}.html" title="{E(k["tema"])}">Il convegno</a></div>'
            f'{gruppo}<h3>{E(s["titolo"])}</h3>{resto}<dl>{crediti}</dl></li>')
    corpo = testata("lapis", "1976 – 2009", "Gli spettacoli",
                    '<p class="sotto">Accanto a ogni convegno, la verifica scenica: un testo scelto insieme '
                    'al tema e un concorso tra registi per riportarlo in scena.</p>', quadro="gelosi") + f"""
{lettura("", '<p class="occhiello">La verifica scenica</p><h2>Dal testo alla scena</h2>',
         f'<div class="prosa">{"".join(intro)}</div>')}
<section class="fascia">
  <header class="capo">
    <p class="occhiello">Le locandine</p>
    <h2>{len(spettacoli)} messe in scena</h2>
  </header>
  <ol class="locandine">{"".join(carte)}</ol>
</section>
"""
    pagina("spettacoli.html", "Gli spettacoli di teatro medievale e rinascimentale · EvoDrama", corpo,
           "Gli spettacoli promossi e realizzati dal Centro Studi sul Teatro Medioevale e Rinascimentale "
           "dal 1976 al 2009: titoli, registi, compagnie, luoghi.", sezione="spettacoli.html")


def pagina_pubblicazioni(intro, note, volumi):
    altezza = {"minio": 84, "oro": 90, "lapis": 100, "verderame": 95, "porpora": 88}
    dorsi = "".join(
        f'<a href="#v{v["anno"]}" data-c="{v["colore"]}" style="--f:{v["prezzo"]};'
        f'--h:{altezza[v["colore"]]}%" title="{v["anno"]} · {E(v["titolo"])}"><b>{v["anno"]}</b>'
        f'<span>{E(v["titolo"])}</span></a>' for v in volumi)
    editori = []
    for _, nome, col in EDITORI:
        n = sum(1 for v in volumi if v["editore"] == nome)
        editori.append(f'<span data-c="{col}"><i></i>{nome} <b>{n}</b></span>')
    righe = "".join(
        f'<li id="v{v["anno"]}" data-c="{v["colore"]}"><a class="anno" href="convegni/{v["anno"]}.html">{v["anno"]}</a>'
        f'<div><h3>{E(v["titolo"])}</h3><p>{E(v["dati"])}</p></div>'
        f'<p class="prezzo"><span>€</span>{v["prezzo"]}</p></li>' for v in volumi)
    corpo = testata("verderame", "Gli atti dei convegni", "Le pubblicazioni",
                    '<p class="sotto">Ogni convegno ha il suo volume, pubblicato un anno dopo e presentato '
                    'al convegno successivo.</p>', quadro="terenzio") + f"""
<section class="fascia scaffale-sez">
  <header class="capo">
    <p class="occhiello">Lo scaffale</p>
    <h2>{len(volumi)} volumi, cinque editori</h2>
    <p class="sotto">Il colore indica l’editore, lo spessore il prezzo di listino. Tocca un dorso per aprire la scheda.</p>
  </header>
  <div class="scaffale-scorri"><div class="scaffale">{dorsi}</div></div>
  <div class="legenda">{"".join(editori)}</div>
</section>
{lettura("", '<p class="occhiello">La collana</p><h2>Un volume per ogni convegno</h2>',
         f'<div class="prosa">{"".join(intro)}</div>')}
<section class="fascia">
  <header class="capo">
    <p class="occhiello">Il catalogo</p>
    <h2>Atti dei convegni internazionali</h2>
  </header>
  <ol class="catalogo">{righe}</ol>
  <div class="prosa listino"><p class="nota">Prezzi e contatti sono quelli del listino pubblicato sul sito nel 2015.</p>{"".join(note)}</div>
</section>
"""
    pagina("pubblicazioni.html", "Gli atti dei convegni: le pubblicazioni · EvoDrama", corpo,
           "Gli atti dei convegni internazionali del Centro Studi sul Teatro Medioevale e Rinascimentale: "
           "34 volumi dal 1976 al 2009.", sezione="pubblicazioni.html")


def pagina_relatori(persone, convegni):
    col_anno = {k["anno"]: k["colore"] for k in convegni}
    ordinate = sorted(persone.items())
    assidui = sorted(persone.values(), key=lambda p: (-len(p["anni"]), p["label"]))[:12]
    mx = len(assidui[0]["anni"])
    barre = "".join(
        f'<li><a href="#p-{slug(p["key"])}"><span class="n">{E(nome_naturale(p["label"]))}</span>'
        f'<span class="b" style="--w:{len(p["anni"]) / mx * 100:.0f}%"></span>'
        f'<b>{len(p["anni"])}</b></a></li>' for p in assidui)
    lettere, blocchi, cur = [], [], None
    for key, p in ordinate:
        iniz = key[0].upper()
        if iniz != cur:
            if cur is not None:
                blocchi.append("</ul></section>")
            blocchi.append(f'<section class="lettera" id="l-{iniz}"><h2>{iniz}</h2><ul>')
            lettere.append(f'<a href="#l-{iniz}">{iniz}</a>')
            cur = iniz
        voci = []
        for y in sorted(p["anni"]):
            titoli = [t for a, t in p["interventi"] if a == y and t] or [""]
            for t in titoli:
                voci.append(f'<li><a href="convegni/{y}.html" data-c="{col_anno[y]}">{y}</a>'
                            f'{f"<span>{t}</span>" if t else ""}</li>')
        blocchi.append(f'<li class="persona" id="p-{slug(key)}" data-k="{E(key)}">'
                       f'<h3>{E(p["label"])}</h3><ul>{"".join(voci)}</ul></li>')
    blocchi.append("</ul></section>")
    corpo = testata("porpora", "Indice dei nomi", "I relatori",
                    f'<p class="sotto">{len(persone)} studiosi hanno portato una relazione ai convegni. '
                    'Per ciascuno, gli anni e i titoli degli interventi.</p>', quadro="terenzio-nomi") + f"""
<section class="fascia assidui">
  <header class="capo">
    <p class="occhiello">I più presenti</p>
    <h2>Chi è tornato più volte</h2>
    <p class="sotto">Secondo i programmi: in quanti convegni ciascuno compare tra i relatori.</p>
  </header>
  <ol>{barre}</ol>
</section>
<section class="fascia rubrica">
  <div class="cerca">
    <label for="cerca">Cerca un nome</label>
    <input id="cerca" type="search" placeholder="per esempio: Borsellino" autocomplete="off">
    <p class="esito" aria-live="polite"></p>
  </div>
  <nav class="alfabeto" aria-label="Iniziali">{"".join(lettere)}</nav>
  <div class="nomi">{"".join(blocchi)}</div>
  <p class="nota">L’indice è ricavato dai programmi dei convegni: i nomi sono quelli che vi compaiono in maiuscolo
  come relatori. Saluti, presidenze e tavole rotonde non sono compresi.</p>
</section>
"""
    pagina("relatori.html", "I relatori dei convegni, 1976 – 2009 · EvoDrama", corpo,
           f"Indice dei {len(persone)} relatori dei convegni del Centro Studi sul Teatro Medioevale e "
           "Rinascimentale, con gli anni e i titoli degli interventi.", sezione="relatori.html")


def pagina_prosperi():
    _, _, bio = L.find_post(97)
    L.tidy(bio)
    par = [p for p in bio.find_all("p")]
    if par and norm(par[0].get_text(" ")).startswith("Mario Prosperi (1940"):
        par = par[1:]
    bio_html = "".join(f"<p>{L.inner(p)}</p>" for p in par)
    _, _, ric = L.find_post(100)
    L.tidy(ric)
    rp = [p for p in ric.find_all("p")]
    while rp and (norm(rp[0].get_text(" ")).upper().startswith(("RICORDO DI", "DI FEDERICO"))):
        rp = rp[1:]
    ric_html = "".join(f"<p>{L.inner(p)}</p>" for p in rp).replace("<p>", '<p class="primo">', 1)
    corpo = testata("inchiostro", "1940 – 2014", "Mario Prosperi",
                    '<p class="sotto">Drammaturgo, regista, attore. Per il Centro mise in scena '
                    '«La cortigiana», «Ippanda» e la «Farsa di Maître Pathelin».</p>', quadro="gelosi-pantalone") + f"""
<nav class="sottonav" aria-label="In questa pagina">
  <a href="#ricordo">Il ricordo di Federico Doglio</a><a href="#vita">La vita e il teatro</a>
</nav>
{lettura("ricordo", '<p class="occhiello">21 novembre 2014</p><h2>Ricordo di Mario Prosperi</h2>'
         '<p class="firma">di Federico Doglio</p>', f'<div class="prosa">{ric_html}</div>')}
{lettura("vita", '<p class="occhiello">Profilo</p><h2>La vita e il teatro</h2>',
         f'<div class="prosa">{bio_html}</div><p class="rimandi">Le sue regie per il Centro:'
         '<a href="convegni/2001.html">2001</a> <a href="convegni/2006.html">2006</a> '
         '<a href="convegni/2007.html">2007</a></p>')}
"""
    pagina("prosperi.html", "Mario Prosperi (1940 – 2014) · EvoDrama", corpo,
           "Mario Prosperi, drammaturgo e regista: il profilo e il ricordo di Federico Doglio.",
           sezione="prosperi.html")


def leggi_notizie():
    out = []
    for pid in [1, 120, 131, 141, 146, 149, 152]:
        t, d, c = L.find_post(pid)
        L.tidy(c)
        y, mo, da = d[:10].split("-")
        out.append({"id": f"n{pid}", "titolo": t, "iso": d[:10], "giorno": int(da), "mese": MESI[int(mo) - 1],
                    "anno": y, "data": f"{int(da)} {MESI[int(mo) - 1]} {y}", "corpo": L.inner(c),
                    "lang": "en" if pid == 1 else ""})
    return out


def pagina_notizie(notizie):
    art = "".join(
        f'<article class="notizia" id="{n["id"]}"{" lang=\"en\"" if n["lang"] else ""}>'
        f'<time datetime="{n["iso"]}"><b>{n["giorno"]}</b><span>{n["mese"]}<br>{n["anno"]}</span></time>'
        f'<div><h2>{E(n["titolo"])}</h2><div class="prosa">{n["corpo"]}</div></div></article>'
        for n in reversed(notizie))
    corpo = testata("notte", "2015", "Notizie dal Centro",
                    '<p class="sotto">Chiusi i convegni, il Centro apre il sito: la giornata di Orte, '
                    'il ritorno a Viterbo, l’archivio di documentari e registrazioni.</p>', quadro="serlio-strada") + f"""
<section class="fascia notizie">{art}</section>
"""
    pagina("notizie.html", "Notizie dal Centro, 2015 · EvoDrama", corpo,
           "Le notizie pubblicate su evodrama.net nel 2015 dal Centro Studi sul Teatro Medioevale e Rinascimentale: convegni, spettacoli, ricordi.", sezione="notizie.html")


# --------------------------------------------------------------------------- montaggio
def pagina_404():
    corpo = testata("inchiostro", "Pagina non trovata", "Questa pagina non c’è",
                    '<p class="sotto">L’indirizzo che hai seguito non esiste in questo archivio.</p>') + """
<section class="fascia lettura sola">
  <div class="prosa">
    <p>Se veniva dal vecchio <em>evodrama.net</em>, i contenuti sono tutti qui: parti dai
    <a href="/convegni/index.html">convegni</a>, dagli <a href="/spettacoli.html">spettacoli</a> o
    dall’<a href="/relatori.html">indice dei relatori</a>, oppure sfoglia
    <a href="/source/index.html">il sito originale com’era</a>.</p>
    <p><a href="/index.html">Torna alla pagina iniziale&nbsp;→</a></p>
  </div>
</section>
"""
    pagina("404.html", "Pagina non trovata · EvoDrama", corpo, "Pagina non trovata nell’archivio di evodrama.net.",
           indicizza=False, root="/")


def sitemap():
    def prio(p):
        return "1.0" if p == "index.html" else "0.6" if p.startswith("convegni/1") or p.startswith("convegni/2") else "0.8"
    righe = "".join(f"  <url><loc>{SITO}{'' if p == 'index.html' else p}</loc><lastmod>{GIORNO_BUILD}</lastmod>"
                    f"<priority>{prio(p)}</priority></url>\n" for p in PAGINE)
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n'
                                     '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                                     f"{righe}</urlset>\n", encoding="utf-8")
    (OUT / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITO}sitemap.xml\n", encoding="utf-8")


def build():
    temi = L.convegni_list()
    indice, interventi, convegni = {}, {}, []
    for anno in sorted(L.CONVEGNI):
        prima = {k: set(v[1]) for k, v in indice.items()}
        k = prepara_convegno(anno, indice, interventi)
        tema, luogo = temi.get(anno, ("", ""))
        k["tema"] = tema
        k["luogo"] = leggi_luogo(luogo)
        k["citta"], k["anche"] = k["luogo"]["citta"], k["luogo"]["anche"]
        k["colore"] = COLORE_CITTA[k["citta"]]
        k["relatori"] = [key for key, v in indice.items() if anno in v[1] and anno not in prima.get(key, ())]
        convegni.append(k)
    persone = {key: {"key": key, "label": label, "anni": anni, "interventi": interventi.get(key, [])}
               for key, (label, anni) in indice.items()}

    intro_sp, spettacoli = leggi_spettacoli()
    intro_pub, note_pub, volumi = leggi_pubblicazioni()
    notizie = leggi_notizie()

    pagina_home(convegni, spettacoli, volumi, persone, notizie)
    pagina_centro(convegni)
    pagina_convegni(convegni, spettacoli)
    for k in convegni:
        pagina_convegno(k, convegni, spettacoli, volumi)
    pagina_spettacoli(intro_sp, spettacoli, convegni)
    pagina_pubblicazioni(intro_pub, note_pub, volumi)
    pagina_relatori(persone, convegni)
    pagina_prosperi()
    pagina_notizie(notizie)
    pagina_404()
    sitemap()
    n_int = sum(len(v) for v in interventi.values())
    print(f"{len(convegni)} convegni, {len(spettacoli)} spettacoli, {len(volumi)} volumi, "
          f"{len(persone)} relatori, {n_int} interventi con titolo")
    return convegni, spettacoli, volumi, persone


if __name__ == "__main__":
    build()
