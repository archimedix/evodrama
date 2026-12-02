# AGENTS.md — EvoDrama

Istruzioni per chi lavora su questa repo con un agente. Cosa contiene e come si rigenera sta nel
`README.md`: leggilo prima.

## In breve

- `docs/` è il sito pubblico, servito da GitHub Pages (branch `main`, cartella `/docs`) su
  `evodrama.archimedix.net`. Quello che finisce in `docs/` è online al push successivo.
- `docs/source/` è il sito originale ed è **la fonte di tutti i testi**. Non si riscrive e non si
  rinominano i file: `libro/build.py` li cerca per nome (`PAGES`) e per id dei post.
- Le pagine HTML di `docs/` (radice e `convegni/`) sono **generate** da `sito/build.py`: si cambia il
  generatore, mai l'HTML a mano. `docs/assets/` invece si scrive a mano.
- `docs/EvoDrama.pdf` è generato da `libro/build.py --pdf`. Il volume è approvato: non si cambia
  l'impaginazione senza una richiesta esplicita.

## Lavorare

```bash
.venv/bin/python sito/build.py                                                     # pagine del sito
DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib .venv/bin/python libro/build.py --pdf  # volume
python3 -m http.server -d docs 8766                                                # anteprima
```

- Dopo una modifica a `libro/build.py` rigenera **sia** il sito **sia** il volume: il sito importa le sue
  funzioni.
- Per un cambiamento che non deve toccare i contenuti, salva le pagine generate prima, rigenera e
  confronta con `diff -r`. Devono uscire identiche.
- `sito.css` e `sito.js` hanno un'impronta (`?v=`) calcolata dal build: dopo averli modificati rilancia
  `sito/build.py`, altrimenti i browser tengono la copia vecchia.
- Controlla le pagine a 1440 px e a 375 px. Prima di uno screenshot chiudi le animazioni con
  `document.getAnimations().forEach(a => a.finish())`.
- I collegamenti restano relativi: il sito deve funzionare anche aprendo `docs/index.html` dal disco.
  Fa eccezione `404.html`, che GitHub Pages serve a qualunque profondità: lì i percorsi partono da `/`.
- Una pagina nuova passa da `pagina()`: così entra nella sitemap e riceve canonical, Open Graph e dati
  strutturati. Le pagine di `docs/source` restano `noindex`.

## Scelte da rispettare

- I testi sono quelli del sito originale. Nuovi sono solo titoli di sezione, sottotitoli e righe di
  raccordo.
- Sui dipinti non vanno scritte né didascalie: sono solo una scelta grafica. Il colore lo dà il CSS
  (`mix-blend-mode`) su immagini in scala di grigi.
- Il carattere gotico (Grenze Gotisch) piace e resta. Niente stelle o decorazioni natalizie.
- Il marchio (quadrilobo con «ED») è generato da `sito/marchio.py`: i file `marchio*` non si ritoccano a
  mano. Nel volume si usa la versione a un colore.
- La dedica a Tadek sta solo nel PDF (`DEDICA_IN_HOME = False`).
- Nel PDF la dedica è firmata «Archimedix» e il colophon dell'ultima pagina lo indica come autore del
  progetto grafico e dell'impaginazione.
- In fondo al sito c'è «Made with love by archimedix».
- Lingua dei testi e dei commenti nel codice: italiano.

## Git

I commit e i push li fa l'utente: prepara le modifiche e lasciale nel working tree. `.venv/`,
`libro/index.html`, `libro/EvoDrama.pdf` e gli zip sono ignorati.
