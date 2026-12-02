# EvoDrama

L'archivio di **evodrama.net**, il sito del Centro Studi sul Teatro Medioevale e Rinascimentale fondato a
Viterbo nel 1975 da Federico Doglio e curato in rete da Tadeusz Lewicki. Contiene i 34 convegni
internazionali dal 1976 al 2009, le messe in scena, le pubblicazioni e l'indice dei relatori.

Qui il sito ha una forma nuova: pagine statiche che si leggono bene da computer e da telefono, un volume in
PDF e, accanto, il sito originale così com'era.

- **Il sito**: <https://evodrama.archimedix.net>
- **Il sito originale**: <https://evodrama.archimedix.net/source/>
- **Il volume in PDF**: <https://evodrama.archimedix.net/EvoDrama.pdf>

## Com'è fatta la repo

```
evodrama/
├── docs/            il sito pubblicato da GitHub Pages
│   ├── index.html, centro.html, …   pagine generate da sito/build.py
│   ├── convegni/                    una pagina per convegno, generate
│   ├── assets/                      stile, script, caratteri e immagini (si scrivono a mano)
│   ├── EvoDrama.pdf                 il volume, generato da libro/build.py
│   ├── source/                      il sito originale (copia dell'aprile 2024), ripulito
│   └── CNAME, .nojekyll             dominio e impostazioni di GitHub Pages
├── sito/build.py    genera le pagine di docs/ leggendo docs/source
├── sito/marchio.py  disegna il marchio (favicon, barra del sito, volume)
└── libro/           genera il volume: build.py, template.html, style.css, stampa.css, fonts/, img/
```

Tutti i testi vengono da `docs/source`: i due generatori lo leggono, lo smontano e lo ricompongono.
`sito/build.py` riusa le funzioni di `libro/build.py`, quindi una correzione nella lettura dei testi
vale per entrambi.

## Rigenerare

```bash
python3 -m venv .venv && .venv/bin/pip install beautifulsoup4 weasyprint
```

```bash
.venv/bin/python sito/build.py
```

```bash
DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib .venv/bin/python libro/build.py --pdf
```

Il primo comando scrive le pagine HTML in `docs/`, con `404.html`, `sitemap.xml` e `robots.txt`. Il secondo scrive `libro/index.html`, la pagina unica
da cui si stampa, e il volume `docs/EvoDrama.pdf`. Su macOS WeasyPrint vuole `pango` di Homebrew
(`brew install pango`). Per vedere il sito in locale basta aprire `docs/index.html`: i collegamenti sono
tutti relativi.

## Il sito

- `index.html`: i 34 anni dei convegni da sfogliare e filtrare per città.
- `centro.html`: il Centro, la storia anno per anno, personaggi e luoghi, contatti.
- `convegni/`: l'elenco e una pagina per convegno, con il programma giorno per giorno.
- `spettacoli.html`: le 40 messe in scena come locandine.
- `pubblicazioni.html`: lo scaffale degli atti e il catalogo con il listino del 2015.
- `relatori.html`: l'indice dei relatori con i titoli degli interventi e la ricerca per nome.
- `prosperi.html`, `notizie.html`: il ricordo di Mario Prosperi e le notizie del 2015.

I testi sono quelli del sito originale. Sono nuovi i titoli delle sezioni, i sottotitoli delle pagine e le
poche righe di raccordo. Nei programmi i nomi dei relatori sono scritti in forma normale e portano
all'indice. Alcune date con refusi evidenti sono corrette: l'elenco è in `GIORNI_CORRETTI`.

I colori indicano le città (Viterbo, Roma, Vicenza, Anagni) e, nello scaffale, gli editori. I caratteri
sono Grenze Gotisch e Alegreya, serviti da `docs/assets/fonts`.

## Motori di ricerca

Ogni pagina ha titolo e descrizione propri, l'indirizzo canonico su `evodrama.archimedix.net`, l'anteprima
per i social (`assets/img/condivisione.png`, generata da `sito/marchio.py`) e i dati strutturati di
schema.org: il sito, il Centro con i nomi alternativi (`evodrama.net`, «Teatro Medievale») e, nelle pagine
dei convegni, l'evento con date e luogo. La sitemap elenca le pagine del sito nuovo; quando cambiano i
contenuti aggiorna `GIORNO_BUILD` in `sito/build.py`. Le pagine di `docs/source` hanno `noindex`: sono
una copia dei testi già presenti nel sito nuovo.

La sitemap è inviata a Google Search Console (proprietà `sc-domain:archimedix.net`). Per Bing e gli altri
motori che usano IndexNow la chiave è `docs/5ca377a145f7e28ba61fdb218e037159.txt`: dopo un cambiamento si possono segnalare le pagine
con una richiesta a `https://api.indexnow.org/indexnow` (host, key e `urlList`).

## Il volume

17×24 cm, con testatine, numeri di pagina, indice generale con le pagine, tavola cronologica e indice dei
relatori. La dedica a Tadek sta in cima a `libro/build.py` (`DEDICA`). Nel sito non compare, ma la
costante `DEDICA_IN_HOME = True` in `sito/build.py` la mette come biglietto nella pagina iniziale. I
caratteri del volume sono EB Garamond e Cinzel.

## Il sito originale

`docs/source` è la copia di evodrama.net fatta con HTTrack il 7 aprile 2024, un WordPress con il tema
Twenty Eleven. Dalla copia sono stati tolti i feed, le pagine di reindirizzamento, la ricerca, i moduli
dei commenti, gli script e i metadati di WordPress, che senza il server non funzionavano. Testi, pagine,
menu e stile sono rimasti com'erano. In cima a ogni pagina c'è una nota che rimanda al sito nuovo, e
nella testa un `noindex` perché i motori di ricerca mostrino il sito nuovo e non la copia.

I nomi dei file (`index5c7e.html`, …) sono quelli dati da HTTrack: i generatori li usano, quindi non si
cambiano.

## Il marchio

Le iniziali «ED» in Grenze Gotisch dentro un quadrilobo gotico. `sito/marchio.py` ricava le lettere
dai contorni del carattere, così il marchio non dipende dal font, e scrive `docs/assets/img/marchio.svg`
(a colori: favicon, barra e piede del sito), `docs/assets/img/marchio-180.png` (icona per la schermata
Home dei telefoni) e `libro/img/marchio.svg` (a un colore, in copertina e nel colophon del volume).
Va rilanciato solo per cambiare il disegno:

```bash
DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib .venv/bin/python sito/marchio.py
```

## Immagini

La hero della pagina iniziale (`fregio.jpg`) e le testate delle sezioni (`q-*.jpg`) usano tre delle sei
immagini del banner del sito originale (`docs/assets/img/banner.jpg`), ritrovate in alta risoluzione su
Wikimedia Commons. Sono salvate in scala di grigi e il colore lo dà il CSS, stampandole nel colore della
pagina.

- **Terenzio, *Comoediae*, Lione, Jean Trechsel, 1493**: xilografia dell'*Eunuchus*
  (Bibliothèque nationale de France, ark:/12148/btv1b2200023b), pubblico dominio.
- **La compagnia dei Gelosi**, dipinto fiammingo della fine del Cinquecento (Parigi, Musée Carnavalet),
  pubblico dominio.
- **Sebastiano Serlio, *Scena comica***, dal Secondo libro di prospettiva, 1545
  (The Metropolitan Museum of Art, Open Access), CC0.

Gli altri tre riquadri del banner (l'incisione color seppia ai due lati e la miniatura con le scritte)
non sono identificati con sicurezza.

## Licenze

- Codice (generatori, stile, script): MIT, vedi `LICENSE`.
- Testi: del Centro Studi sul Teatro Medioevale e Rinascimentale e dei loro autori, ripubblicati qui a
  scopo d'archivio.
- Caratteri: SIL Open Font License.
- Immagini: come indicato sopra.

Made with love by archimedix.
