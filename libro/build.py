#!/usr/bin/env python3
"""Ricompone i contenuti di evodrama.net (il sito originale, in ../docs/source) in un unico libro.

Uso:
    python build.py            # scrive index.html, la pagina unica da cui si stampa il volume
    python build.py --pdf      # scrive anche ../docs/EvoDrama.pdf con WeasyPrint

Su macOS WeasyPrint vuole le librerie di Homebrew:
    DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib python build.py --pdf
"""
import html
import warnings
import re
import sys
import unicodedata
from pathlib import Path

from bs4 import BeautifulSoup, NavigableString, Tag, XMLParsedAsHTMLWarning

warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

HERE = Path(__file__).resolve().parent
WEB = HERE.parent / "docs" / "source"
PDF = HERE.parent / "docs" / "EvoDrama.pdf"

# --------------------------------------------------------------------------- dedica
# Testo della dedica in apertura del libro: modificalo qui.
DEDICA = """
<p>Caro Tadek,</p>
<p>il dominio <em>evodrama.net</em> è scaduto, ma quello che c’era dentro no.
In queste pagine ho raccolto tutto il sito del Centro: la storia, i trentaquattro convegni,
gli spettacoli, le pubblicazioni e le notizie degli ultimi anni.</p>
<p>Perché quarant’anni di ricerca e di teatro restino a portata di mano,
anche senza un indirizzo web.</p>
<p class="firma">Archimedix</p>
"""

# --------------------------------------------------------------------------- sorgenti
PAGES = {  # post id -> file del mirror
    "4": "index5c7e.html", "1": "index.html", "6": "index5534.html", "41": "index4e71.html",
    "23": "index32ec.html", "38": "index3f9d.html", "18": "index1469.html", "44": "indexb60b.html",
    "97": "indexfff9.html", "100": "index7e76.html", "120": "index2c90.html", "131": "indexb31a.html",
    "141": "index269b.html", "146": "indexb31a.html", "149": "index8bc8.html", "152": "index1611.html",
}
CONVEGNI = {  # anno -> post id della pagina del convegno
    1976: 158, 1977: 165, 1978: 171, 1979: 176, 1980: 179, 1981: 181, 1982: 185, 1983: 190,
    1984: 212, 1985: 216, 1986: 219, 1987: 221, 1988: 223, 1989: 226, 1990: 286, 1991: 289,
    1992: 292, 1993: 295, 1994: 298, 1995: 302, 1996: 306, 1997: 310, 1998: 316, 1999: 318,
    2000: 321, 2001: 326, 2002: 331, 2003: 281, 2004: 336, 2005: 340, 2006: 354, 2007: 363,
    2008: 367, 2009: 370,
}

_cache = {}


def soup_of(fname):
    if fname not in _cache:
        _cache[fname] = BeautifulSoup((WEB / fname).read_text(encoding="utf-8"), "html.parser")
    return _cache[fname]


def find_post(pid):
    """Restituisce (titolo, data ISO, nodo entry-content) del post/pagina con id pid."""
    candidates = [PAGES.get(str(pid))] if str(pid) in PAGES else []
    candidates += sorted(p.name for p in WEB.glob("index*.html"))
    for fname in candidates:
        if not fname:
            continue
        art = soup_of(fname).find("article", id=f"post-{pid}")
        if art and art.select_one(".entry-content"):
            title = art.select_one(".entry-title").get_text(" ", strip=True)
            t = art.find("time")
            return title, (t.get("datetime", "") if t else ""), art.select_one(".entry-content")
    raise KeyError(pid)


# --------------------------------------------------------------------------- pulizia
WEEKDAY = re.compile(r"^((luned|marted|mercoled|gioved|venerd)[iì]'?|sabato|domenica)(\s|,|$)", re.I)
_UP = r"[A-ZÀ-ÖØ-Þ’'][A-ZÀ-ÖØ-Þ’'\.\-]+"
_NAME = rf"{_UP}(?:\s+{_UP})+"
_ONE = rf"{_NAME}(?:\s*\([^)]*\))?"
CAPS_NAME = re.compile(rf"^({_ONE}(?:\s*(?:[–-]|\be\b)\s*{_ONE})*)\s*(?:,|$)")
NAME_ONLY = re.compile(_NAME)
NOT_NAMES = {"ORE", "PROGRAMMA", "CENTRO", "MINISTERO", "SALA", "TEATRO", "CHIESA", "PALAZZO"}

KEEP = {"p", "strong", "b", "em", "i", "br", "table", "thead", "tbody", "tr", "td", "th",
        "ul", "ol", "li", "h2", "h3", "h4", "h5", "blockquote", "sup", "sub"}


def clean_text(s):
    s = s.replace("­", "").replace(" ", " ")
    s = re.sub(r"[ \t]+", " ", s)
    return s


def tidy(node):
    """Ripulisce in place l'HTML di WordPress: niente stili, link, span; paragrafi vuoti via."""
    for t in node.find_all(["script", "style", "img", "figure", "iframe", "noscript"]):
        t.decompose()
    for t in node.find_all(True):
        if t.name not in KEEP:
            t.unwrap()
            continue
        center = "center" in (t.get("style") or "")
        span = t.get("colspan")
        t.attrs = {"colspan": span} if span else {}
        if center and t.name == "p":
            t["class"] = "c"
        if t.name == "b":
            t.name = "strong"
        if t.name == "i":
            t.name = "em"
    for s in node.find_all(string=True):
        if isinstance(s, NavigableString):
            s.replace_with(clean_text(str(s)))
    # paragrafi vuoti e grassetti/corsivi vuoti
    changed = True
    while changed:
        changed = False
        for t in node.find_all(["p", "strong", "em", "li"]):
            if not t.get_text(strip=True) and not t.find(["br", "table"]):
                t.decompose()
                changed = True
    # titoli interni delle pagine: un livello sotto il titolo del capitolo
    for h in node.find_all(["h2", "h3"]):
        h.name = "h3"
    for t in node.find_all("table"):
        # celle vuote in coda a ogni riga (colonna fantasma di WordPress)
        for tr in t.find_all("tr"):
            tds = tr.find_all("td", recursive=False)
            while tds and not tds[-1].get_text(strip=True) and len(tds) > 1:
                tds.pop().decompose()
        # righe con una sola cella che occupa tutta la tabella: diventano paragrafi prima della tabella
        for tr in t.find_all("tr"):
            tds = tr.find_all("td", recursive=False)
            if len(tds) == 1 and tds[0].get("colspan"):
                for child in list(tds[0].contents):
                    if getattr(child, "name", None) == "p":
                        t.insert_before(child)
                    elif str(child).strip():
                        para = Tag(name="p")
                        para.append(child)
                        t.insert_before(para)
                tr.decompose()
            elif len(tds) == 1 and not tds[0].get_text(strip=True):
                tr.decompose()
        # prima riga tutta in grassetto: è l'intestazione
        first = t.find("tr")
        if first and all(td.find("strong") and td.get_text(strip=True) == td.strong.get_text(strip=True)
                         for td in first.find_all("td") if td.get_text(strip=True)):
            for td in first.find_all("td"):
                td.name = "th"
                if td.strong:
                    td.strong.unwrap()
            thead = Tag(name="thead")
            first.wrap(thead)
            t.insert(0, thead.extract())
        # righe senza la colonna del regista (1981): cella vuota al suo posto
        head = t.find("thead")
        ncol = len(head.find_all("th")) if head else 0
        for tr in t.find_all("tr"):
            tds = tr.find_all("td", recursive=False)
            if ncol == 5 and len(tds) == 4 and not tds[0].get_text(strip=True):
                tds[2].insert_before(Tag(name="td"))
        for td in t.find_all(["td", "th"]):
            for a in ("colspan", "rowspan"):
                td.attrs.pop(a, None)
    # le tabelle scorrono in orizzontale sugli schermi stretti
    for t in node.find_all("table"):
        t.wrap(Tag(name="div", attrs={"class": "tabella-scorre"}))
    # br iniziali/finali nei paragrafi
    for p in node.find_all(["p", "td"]):
        while p.contents and (getattr(p.contents[0], "name", None) == "br" or
                              (isinstance(p.contents[0], NavigableString) and not p.contents[0].strip()
                               and len(p.contents) > 1 and getattr(p.contents[1], "name", None) == "br")):
            p.contents[0].extract()
    return node


def inner(node):
    return "".join(str(c) for c in node.contents).strip()


# --------------------------------------------------------------------------- convegni
ROMAN = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV",
         "XV", "XVI", "XVII", "XVIII", "XIX", "XX", "XXI", "XXII", "XXIII", "XXIV", "XXV", "XXVI",
         "XXVII", "XXVIII", "XXIX", "XXX", "XXXI", "XXXII", "XXXIII"]


def convegni_list():
    """Dalla pagina Convegni: anno -> (tema, luogo e date)."""
    _, _, c = find_post(23)
    out = {}
    for p in c.find_all("p"):
        txt = clean_text(p.get_text(" ", strip=True))
        m = re.match(r"^(19\d\d|20\d\d)\s+(.*)$", txt)
        if not m:
            continue
        year, rest = int(m.group(1)), m.group(2)
        # il tema finisce al punto prima della città
        m2 = re.match(r"^(.*?)\.\s+((?:Viterbo|Roma|Vicenza|Anagni)\b.*)$", rest)
        tema, luogo = (m2.group(1), m2.group(2)) if m2 else (rest, "")
        luogo = re.sub(r"\(\(", "(", luogo)
        out[year] = (tema.strip(), luogo.strip())
    return out


def spettacoli_rows():
    """Dalla tabella Spettacoli: anno -> lista di dict(titolo_html, regia, gruppo, luogo)."""
    _, _, c = find_post(38)
    rows, cur = {}, None
    for tr in c.find_all("tr"):
        tds = tr.find_all("td")
        if len(tds) < 2:
            continue
        y = re.match(r"\s*(\d{4})", tds[0].get_text())
        if y:
            cur = int(y.group(1))
        elif cur is None or not tds[0].get_text(strip=True) == "":
            continue
        # riga d'intestazione di un anno con più spettacoli (es. 1981, 1986): i titoli sono sotto
        if len(tds) < 5 or not tds[-2].get_text(strip=True):
            continue
        ems = [clean_text(e.get_text(" ", strip=True)) for e in tds[1].find_all("em")]
        ems = [e.strip(" .,;:") for e in ems if len(e.strip(" .,;:")) > 2]
        rows.setdefault(cur, []).append(dict(
            titolo=ems[0] if ems else clean_text(tds[1].get_text(" ", strip=True)),
        ))
    return rows


# Cognomi composti, refusi e varianti dello stesso nome: etichetta automatica -> etichetta corretta.
FIX_NOMI = {
    "Alba, Manuael Sito": "Sito Alba, Manuel", "Alba, Manuel Sito": "Sito Alba, Manuel",
    "Asenjo, Julio Alonso": "Alonso Asenjo, Julio",
    "Barcellona, Francesco Scorza": "Scorza Barcellona, Francesco",
    "Benvenuti, Antonia Tissoni": "Tissoni Benvenuti, Antonia",
    "Borque, José Maria Diez": "Díez Borque, José María",
    "Branzini, Giovanni Battista": "Bronzini, Giovanni Battista",
    "Bronzini, Giovanni B.": "Bronzini, Giovanni Battista",
    "Budriesi, Anna Laura Trombetti": "Trombetti Budriesi, Anna Laura",
    "Calvo, Javier Huerta": "Huerta Calvo, Javier",
    "Capano, Carla Perrone": "Perrone Capano, Carla",
    "Cardona, Angel Chiclana": "Chiclana Cardona, Ángel",
    "Carile, Alba Maria Orselli": "Orselli Carile, Alba Maria",
    "Castillo, José Romera": "Romera Castillo, José",
    "Doglio, Introduzione Di Federico": "Doglio, Federico",
    "Esteve, Manuel Gil": "Gil Esteve, Manuel",
    "Estrada, Francisco Lopez": "López Estrada, Francisco",
    "Flaud, Henri Rey": "Rey-Flaud, Henri",
    "Frugoni, Chiara Settis": "Settis Frugoni, Chiara",
    "Gallavotti, Daniela Cavallero": "Gallavotti Cavallero, Daniela",
    "Giovangigli, Orazio Costa": "Costa Giovangigli, Orazio",
    "Jimenez, Felipe Pedraza": "Pedraza Jiménez, Felipe",
    "Messineo, Michela Sacco": "Sacco Messineo, Michela",
    "Morales, Humberto Lopez": "López Morales, Humberto",
    "Nieto, Manuel Fernandez": "Fernández Nieto, Manuel",
    "Ojeda, Maria Del Valle": "Del Valle Ojeda, María",
    "Olivares, Cesar Oliva": "Oliva Olivares, César",
    "Ortega, Francisco Ramos": "Ramos Ortega, Francisco",
    "Palma, Sisto Dalla": "Dalla Palma, Sisto",
    "Pellitero, Aña Alvarez": "Álvarez Pellitero, Ana",
    "Piccaluga, Gabriella Ferri": "Ferri Piccaluga, Gabriella",
    "Picchio, Luciana Stegagno": "Stegagno Picchio, Luciana",
    "Pintor, Irene Romera": "Romera Pintor, Irene",
    "Prieto, Miguel Angel Pérez": "Pérez Priego, Miguel Ángel",
    "Queirazza, Giuliano Gasca": "Gasca Queirazza, Giuliano",
    "Russo, Mauda Bregoli": "Bregoli Russo, Mauda",
    "Santcruz, Luis Quirante": "Quirante Santacruz, Luis",
    "Satriani, Luigi M. Lombardi": "Lombardi Satriani, Luigi Maria",
    "Satriani, Luigi Maria Lombardi": "Lombardi Satriani, Luigi Maria",
    "Serra, Joselita Raspi": "Raspi Serra, Joselita",
    "Simo, Juan Oleza": "Oleza Simó, Juan",
    "Sj, Giuseppe De Gennaro": "De Gennaro, Giuseppe, SJ",
    "Valls, Teresa Ferrer": "Ferrer Valls, Teresa",
    "Via, Claudia Cieri": "Cieri Via, Claudia",
    "Boesch, Sofia Gajano": "Boesch Gajano, Sofia",
    "Gotor, Josè Luis": "Gotor, José Luis",
    "Canet, Josè Luis": "Canet, José Luis",
    "Estrada, Francisco Lòpez": "López Estrada, Francisco",
    "Boesch, Sofia": "Boesch Gajano, Sofia",
    "Costa, Prazio": "Costa Giovangigli, Orazio",
    "Asenjo, Alonso": "Alonso Asenjo, Julio",
    "Barata, Jose’": "Barata, José",
}


def name_key(n):
    """'ROBERTO RUSCONI' -> ('Rusconi, Roberto', chiave di ordinamento)."""
    def cap(w):
        return "-".join("’".join(x[:1].upper() + x[1:].lower() for x in part.split("’"))
                        for part in w.split("-"))
    words = [cap(w) for w in n.replace("'", "’").split()]
    particles = {"De", "Di", "Del", "Della", "Dal", "Da", "Van", "Von", "La", "Le", "Du", "Des", "D’"}
    i = len(words) - 1
    while i > 0 and words[i - 1] in particles:
        i -= 1
    surname, first = " ".join(words[i:]), " ".join(words[:i])
    label = f"{surname}, {first}" if first else surname
    label = FIX_NOMI.get(label, label)
    key = unicodedata.normalize("NFD", label.lower())
    key = "".join(ch for ch in key if not unicodedata.combining(ch))
    return label, key


def mark_programma(c, year, index):
    """Marca giorni, orari e relatori nel programma di un convegno; raccoglie i nomi per l'indice."""
    for p in c.find_all("p"):
        txt = p.get_text(" ", strip=True)
        bold = re.sub(r"\s+", " ", " ".join(b.get_text(" ") for b in p.find_all("strong"))).strip()
        only_strong = bool(bold) and bold == re.sub(r"\s+", " ", txt)
        if only_strong and WEEKDAY.match(txt):
            p.name = "h4"
            for b in p.find_all("strong"):
                b.unwrap()
            p["class"] = "giorno"
        elif only_strong and txt.upper().startswith("PROGRAMMA") and len(txt) < 40:
            p.name = "h3"
            for b in p.find_all("strong"):
                b.unwrap()
            p["class"] = "programma"
        elif only_strong and re.match(r"^Ore\b", txt):
            p["class"] = "ore"
        elif only_strong and re.match(r"^(Relatori|Relazioni|Comunicazioni|Tavola rotonda)\b", txt, re.I):
            p["class"] = "sezione"
        elif re.match(r"^Ore\s+\d", txt) and len(txt) < 90:
            p["class"] = "ore"
        m = CAPS_NAME.match(txt)
        if m and m.group(1).split()[0] not in NOT_NAMES and p.get("class") not in ("c", "ore"):
            raw = m.group(1)
            names = NAME_ONLY.findall(re.sub(r"\([^)]*\)", " ", raw))
            for n in names:
                label, key = name_key(n)
                index.setdefault(key, [label, set()])[1].add(year)
            # avvolge in uno span i nomi in maiuscolo del primo nodo di testo
            first = p.contents[0] if p.contents else None
            if isinstance(first, NavigableString):
                frag = BeautifulSoup(NAME_ONLY.sub(lambda mm: f'<span class="nome">{mm.group(0)}</span>',
                                                   html.escape(str(first)), count=len(names)), "html.parser")
                first.replace_with(frag)
            p["class"] = "rel"


# --------------------------------------------------------------------------- montaggio
def section(id_, title, body, cls="cap", kicker=None):
    k = f'<p class="kicker">{kicker}</p>' if kicker else ""
    return (f'<section class="{cls}" id="{id_}">\n{k}<h2>{title}</h2>\n'
            f'<div class="testo">\n{body}\n</div>\n</section>\n')


def mark_primo(c):
    for p in c.find_all("p", limit=2):
        if len(p.get_text(strip=True)) > 150:
            p["class"] = ((p.get("class") or "") + " primo").strip()
            return


def page_section(pid, id_, title=None, kicker=None):
    t, d, c = find_post(pid)
    tidy(c)
    mark_primo(c)
    return section(id_, title or t, inner(c), kicker=kicker), t, d


def build():
    temi = convegni_list()
    spett = spettacoli_rows()
    toc, parts, index = [], [], {}

    # Introduzione
    s, _, _ = page_section(4, "il-centro", "Il Centro Studi")
    parts.append(s)
    toc.append(("il-centro", "Il Centro Studi", []))

    # Cronologia
    righe = []
    for y in sorted(CONVEGNI):
        tema, luogo = temi.get(y, ("", ""))
        citta = re.match(r"^([A-ZÀ-Ü][a-zà-ü]+)", luogo)
        sp = spett.get(y, [])
        sp_html = "<br>".join(f"<em>{html.escape(x['titolo'])}</em>" for x in sp)
        righe.append(
            f'<tr><td class="anno"><a href="#c{y}">{y}</a></td>'
            f'<td class="tema">{html.escape(tema)}</td>'
            f'<td class="luogo">{citta.group(1) if citta else ""}</td>'
            f'<td class="spett">{sp_html}</td></tr>')
    parts.append(
        '<section class="cap tavola" id="cronologia">\n<p class="kicker">1976 – 2009</p>\n'
        '<h2>Trentaquattro anni in una tavola</h2>\n<div class="testo">\n'
        '<p class="nota">Ogni anno un convegno internazionale e, accanto, la messa in scena di un testo '
        'legato al suo tema.</p>\n'
        '<table class="crono"><thead><tr><th>Anno</th><th>Convegno</th><th>Luogo</th>'
        '<th>Spettacolo</th></tr></thead><tbody>\n' + "\n".join(righe) +
        '\n</tbody></table>\n</div>\n</section>\n')
    toc.append(("cronologia", "Trentaquattro anni in una tavola", []))

    # Parte prima
    parts.append('<section class="parte" id="parte-1"><p class="kicker">Parte prima</p>'
                 '<h1>Il Centro</h1></section>\n')
    sub = []
    for pid, id_, title in [(6, "storia", "Storia"), (41, "personaggi", "Personaggi e luoghi"),
                            (23, "convegni", "I convegni"), (38, "spettacoli", "Gli spettacoli"),
                            (18, "pubblicazioni", "Le pubblicazioni")]:
        s, _, _ = page_section(pid, id_, title)
        if pid == 38:
            s = s.replace("<table>", '<table class="spettacoli">')
        if pid == 18:
            s = s.replace("<table>", '<table class="listino">')
        parts.append(s)
        sub.append((id_, title))
    toc.append(("parte-1", "Parte prima · Il Centro", sub))

    # Parte seconda: i convegni
    parts.append('<section class="parte" id="parte-2"><p class="kicker">Parte seconda</p>'
                 '<h1>I convegni<br><span>1976 – 2009</span></h1></section>\n')
    sub = []
    for n, y in enumerate(sorted(CONVEGNI), 1):
        t, _, c = find_post(CONVEGNI[y])
        tidy(c)
        mark_programma(c, y, index)
        tema = temi.get(y, (t, ""))[0]
        if y == 1983:
            kicker = f"{y} · IV Colloquio della SITM"
        else:
            num = re.search(r"\b([IVXL]+)°?\s", t)
            kicker = f"{y} · {num.group(1) if num else ''} Convegno di studi"
        luogo = temi.get(y, ("", ""))[1]
        body = (f'<p class="luogo-data">{html.escape(luogo)}</p>\n' if luogo else "") + inner(c)
        parts.append(f'<section class="cap convegno" id="c{y}">\n<p class="kicker">{kicker}</p>\n'
                     f'<h2>{html.escape(tema)}</h2>\n<div class="testo">\n{body}\n</div>\n</section>\n')
        sub.append((f"c{y}", f"{y} · {tema}"))
    toc.append(("parte-2", "Parte seconda · I convegni 1976 – 2009", sub))

    # Parte terza: Mario Prosperi
    parts.append('<section class="parte" id="parte-3"><p class="kicker">Parte terza</p>'
                 '<h1>Mario Prosperi<br><span>1940 – 2014</span></h1></section>\n')
    sub = []
    for pid, id_, title in [(97, "prosperi", "Mario Prosperi (1940 – 2014)"),
                            (100, "ricordo-prosperi", "Ricordo di Mario Prosperi")]:
        k = "di Federico Doglio · 21 novembre 2014" if pid == 100 else None
        s, _, _ = page_section(pid, id_, title, kicker=k)
        parts.append(s)
        sub.append((id_, title))
    toc.append(("parte-3", "Parte terza · Mario Prosperi", sub))

    # Parte quarta: notizie
    parts.append('<section class="parte" id="parte-4"><p class="kicker">Parte quarta</p>'
                 '<h1>Notizie dal Centro<br><span>2015</span></h1></section>\n')
    sub = []
    mesi = ["", "gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto",
            "settembre", "ottobre", "novembre", "dicembre"]
    for pid in [1, 120, 131, 141, 146, 149, 152]:
        t, d, c = find_post(pid)
        tidy(c)
        y, mo, da = d[:10].split("-")
        data = f"{int(da)} {mesi[int(mo)]} {y}"
        id_ = f"n{pid}"
        lang = ' lang="en"' if pid == 1 else ""
        parts.append(f'<section class="cap notizia" id="{id_}"{lang}>\n<p class="kicker">{data}</p>\n'
                     f'<h2>{html.escape(t)}</h2>\n<div class="testo">\n{inner(c)}\n</div>\n</section>\n')
        sub.append((id_, t))
    toc.append(("parte-4", "Parte quarta · Notizie dal Centro", sub))

    # Indice dei relatori
    voci = sorted(index.items())
    lettere, cur = [], None
    for key, (label, years) in voci:
        L = key[0].upper()
        if L != cur:
            lettere.append(f'<h3 class="lettera">{L}</h3>')
            cur = L
        anni = ", ".join(f'<a href="#c{y}">{y}</a>' for y in sorted(years))
        lettere.append(f'<p class="voce">{html.escape(label)} <span class="anni">{anni}</span></p>')
    parts.append(section("indice-relatori", "Indice dei relatori",
                         '<p class="nota">Studiosi che hanno tenuto una relazione ai convegni, '
                         'con gli anni dei loro interventi.</p>\n<div class="colonne">\n' +
                         "\n".join(lettere) + "\n</div>", cls="cap indice"))
    toc.append(("indice-relatori", "Indice dei relatori", []))

    # Contatti e colophon
    s, _, _ = page_section(44, "contatti", "Contatti")
    parts.append(s)
    toc.append(("contatti", "Contatti", []))

    # Indice generale
    li = []
    for id_, title, subs in toc:
        inner_li = ""
        if subs:
            inner_li = "<ol>" + "".join(f'<li><a href="#{i}">{html.escape(t)}</a></li>'
                                        for i, t in subs) + "</ol>"
        li.append(f'<li><a href="#{id_}">{html.escape(title)}</a>{inner_li}</li>')
    toc_html = ('<nav class="toc" id="indice"><h2>Indice</h2><ol>' + "".join(li) + "</ol></nav>\n")

    tpl = (HERE / "template.html").read_text(encoding="utf-8")
    out = (tpl.replace("{{DEDICA}}", DEDICA.strip())
              .replace("{{INDICE}}", toc_html)
              .replace("{{CORPO}}", "".join(parts))
              .replace("{{N_RELATORI}}", str(len(index))))
    (HERE / "index.html").write_text(out, encoding="utf-8")
    print(f"index.html: {len(out):,} caratteri, {len(index)} relatori")


def pdf():
    from weasyprint import HTML
    HTML(HERE / "index.html", base_url=str(HERE)).write_pdf(PDF)
    print(f"{PDF.relative_to(HERE.parent)} scritto")


if __name__ == "__main__":
    build()
    if "--pdf" in sys.argv:
        pdf()
