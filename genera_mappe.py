# -*- coding: utf-8 -*-
"""Genera la mappa di RUST_PROJECT.

Uso:  python 01_MAPPE\\genera_mappe.py
Produce, da una sola lettura del disco:
  - 01_MAPPE\\MAPPA_GENERALE.html        la mappa GENERALE: un solo file HTML con tutti i progetti e i SERVIZI;
  - <NN_PROGETTO>\\MAPPA_<NN_PROGETTO>.html   la mappa di livello di ogni progetto (es. 04_CASA\\MAPPA_04_CASA.html),
    con i soli menu di quel progetto e dei suoi micro.
Fonti (lette, mai modificate): 03_CODICI\\CODICI.csv, CLAUDE.md / TODO.md / DONE.md della radice, PROGETTO_*.md (guida alla costruzione) / TODO_<cartella>.md / DONE_<cartella>.md / README_*.MD / CODICI_*.MD di ogni livello,
97_REGOLE\\*.md, PIANO_PROGETTO_RUST.md, README_RUST_PROJECT.MD, 01_MAPPE\\parole_chiave.csv (parole chiave scelte a mano).
Non entrano mai: BAT, LOG, SALVATAGGI, ACCESS e il README personale. 98_TARGET entra come nodo di sola spiegazione (scheda RUOLO da 97_REGOLE\REGOLE.md, capitolo 2 PROCESSO).
I file generati NON si modificano a mano e NON vanno su git. Link diretto a una pagina:  MAPPA_GENERALE.html#04_CASA/04_AUTO@TODO
Log: LOG\\MAPPE\\MP_<data_ora>_LOG.txt. Uscita: 0 OK, 2 errore.
"""
import csv, datetime, html, json, re, sys, unicodedata
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True   # niente __pycache__ in BAT
sys.path.insert(0, str(RADICE / 'BAT'))
import TODO_ACCESI   # lettura delle scadenze, la stessa di /my_todo e del navigatore (regola 2.5.5)
CARTELLA_MP = Path(__file__).resolve().parent
USCITA = CARTELLA_MP / 'MAPPA_GENERALE.html'
STAMP = datetime.datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
LOGDIR = RADICE / 'LOG' / 'MAPPE'
LOGDIR.mkdir(parents=True, exist_ok=True)
LOG = LOGDIR / ('MP_%s_LOG.txt' % STAMP)
AVVISI = [0]

def log(m):
    riga = '[%s] %s' % (datetime.datetime.now().strftime('%H:%M:%S'), m)
    print(riga)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(riga + '\n')

def avviso(m):
    AVVISI[0] += 1
    log('AVVISO: ' + m)

# stessi colori delle schede di Windows Terminal (BAT\AVVIA_CLAUDE_AGGIORNA_PROFILI_WT.ps1)
COLORI = {'01': '#828282', '02': '#8D6E63', '03': '#F2C94C', '04': '#27AE60', '05': '#F2994A', '06': '#2F80ED',
          '07': '#9B51E0', '08': '#F06292', '09': '#56CCF2', '10': '#C0CA33', '50': '#283593', '94': '#00838F', '95': '#AD1457', '96': '#BDBDBD', '97': '#4F4F4F', '98': '#795548', '99': '#16A085'}
COLORE_SERVIZI = '#37474f'
DESC_TOP = {'01_MAPPE': 'mappa HTML', '02_BASE': 'librerie comuni', '03_CODICI': 'catalogo dei codici',
            '96_LIB': 'librerie di servizio', '97_REGOLE': 'regole in dettaglio', '95_HASH': 'file hash di controllo (impronta del progetto)', '98_TARGET': 'build di Cargo (fuori da git)', '99_PROG': 'PROGRAMMA GENERALE e consegna al cliente'}
# non navigabili: servizi e cartelle di lavoro (si riconoscono dal nome)
ESCLUSE_TOP = set()
NASCOSTE = {'src', '.git', 'target', '.cargo', 'TEMPLATE_MICRO', '__pycache__'}

# ------------------------------------------------------------------ markdown minimo
def slug(testo):
    """Indirizzo di un titolo: minuscole, senza accenti e senza segni (`Errori e log` -> `errori-e-log`).
    Ogni titolo dei .md riceve id="h-<slug>"; un link #<menu>@<scheda>~<slug> apre la scheda e scorre fino al titolo."""
    t = unicodedata.normalize('NFKD', re.sub(r'[`*]', '', testo)).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', t).strip('-')


def inline(s):
    s = html.escape(s, quote=False)
    out = []
    for p in re.split(r'(`[^`]+`)', s):
        if p.startswith('`') and p.endswith('`') and len(p) > 1:
            out.append('<code>%s</code>' % p[1:-1]); continue
        p = re.sub(r'\*\*([^*]+)\*\*', r'<b>\1</b>', p)
        p = re.sub(r'(?<![\w*])\*([^*\s][^*]*)\*(?![\w*])', r'<i>\1</i>', p)
        def link(m):
            testo, url = m.group(1), m.group(2)
            if re.match(r'^(https?:|file:)', url):
                return '<a href="%s" target="_blank" rel="noopener">%s</a>' % (url, testo)
            return '<span class="rif" title="%s">%s</span>' % (url, testo)
        out.append(re.sub(r'\[([^\]]+)\]\(([^)]+)\)', link, p))
    return ''.join(out)

def md(testo):
    righe = testo.replace('\r\n', '\n').replace('\r', '\n').split('\n')
    out, i, n = [], 0, len(righe)
    lista = []
    def chiudi_liste():
        while lista:
            out.append('</li></ul>'); lista.pop()
    while i < n:
        r = righe[i]
        if r.strip().startswith('```'):
            chiudi_liste(); i += 1; blocco = []
            while i < n and not righe[i].strip().startswith('```'):
                blocco.append(righe[i]); i += 1
            out.append('<pre><code>%s</code></pre>' % html.escape('\n'.join(blocco), quote=False)); i += 1; continue
        if r.strip().startswith('|') and i + 1 < n and re.match(r'^\s*\|?[\s:\-|]+\|?\s*$', righe[i + 1]) and '-' in righe[i + 1]:
            chiudi_liste()
            def celle(x):
                x = x.strip()
                if x.startswith('|'): x = x[1:]
                if x.endswith('|'): x = x[:-1]
                return [c.strip().replace('\\|', '|') for c in re.split(r'(?<!\\)\|', x)]   # '\|' = barra dentro una cella
            testa = celle(r); i += 2; corpo = []
            while i < n and righe[i].strip().startswith('|'):
                corpo.append(celle(righe[i])); i += 1
            h = '<table><thead><tr>%s</tr></thead><tbody>' % ''.join('<th>%s</th>' % inline(c) for c in testa)
            for c in corpo:
                # riga di una regola (k.m.n): ha un suo indirizzo, per i rimandi "regola 2.5.9" delle altre pagine (regola 2.8.9)
                chi = ' id="h-r%s"' % c[0].replace('.', '-') if re.match(r'^\d+\.\d+\.\d+$', c[0]) else ''
                h += '<tr%s>%s</tr>' % (chi, ''.join('<td>%s</td>' % inline(x) for x in c))
            out.append(h + '</tbody></table>'); continue
        m = re.match(r'^(#{1,6})\s+(.*)$', r)
        if m:
            chiudi_liste(); l = len(m.group(1)); out.append('<h%d id="h-%s">%s</h%d>' % (l, slug(m.group(2)), inline(m.group(2)), l)); i += 1; continue
        if re.match(r'^\s*(-{3,}|\*{3,})\s*$', r):
            chiudi_liste(); out.append('<hr>'); i += 1; continue
        m = re.match(r'^(\s*)([-*]|\d+\.)\s+(.*)$', r)
        if m:
            ind = len(m.group(1))
            if not lista or ind > lista[-1]:
                out.append('<ul>'); lista.append(ind)
            else:
                while len(lista) > 1 and ind < lista[-1]:
                    out.append('</li></ul>'); lista.pop()
                out.append('</li>')
            out.append('<li>%s' % inline(m.group(3))); i += 1; continue
        if r.startswith('>'):
            chiudi_liste(); out.append('<blockquote>%s</blockquote>' % inline(r.lstrip('> '))); i += 1; continue
        if r.strip() == '':
            if lista and i + 1 < n and re.match(r'^\s+\S', righe[i + 1]): i += 1; continue
            chiudi_liste(); i += 1; continue
        if lista and re.match(r'^\s+\S', r):
            out.append(' ' + inline(r.strip())); i += 1; continue
        chiudi_liste()
        par = [r.strip()]; i += 1
        while i < n and righe[i].strip() and not re.match(r'^(#{1,6}\s|\s*([-*]|\d+\.)\s|```|\||>|\s*-{3,}\s*$)', righe[i]):
            par.append(righe[i].strip()); i += 1
        out.append('<p>%s</p>' % inline(' '.join(par)))
    chiudi_liste()
    return '\n'.join(out)

def leggi(p):
    for enc in ('utf-8-sig', 'cp1252'):
        try:
            return Path(p).read_text(encoding=enc)
        except Exception:
            continue
    return ''

def sezione(testo, titolo):
    """Corpo della sezione '## titolo' o '### titolo' (anche numerata: '### 2.1 Git', REGOLE.md) fino al titolo seguente
    di pari livello o superiore; '' se manca."""
    t = testo.replace('\r\n', '\n')
    m = re.search(r'^(#{2,3}) (?:[\d.]+ )?%s[^\n]*\n' % re.escape(titolo), t, re.M)
    if not m: return ''
    fine = re.compile(r'^#{2,%d} ' % len(m.group(1)), re.M).search(t, m.end())
    return t[m.end():fine.start() if fine else len(t)]

def file_url(p): return 'file:///' + str(p).replace('\\', '/')

# ------------------------------------------------------------------ catalogo e parole chiave
catalogo, righe_cat = {}, []
csv_path = RADICE / '03_CODICI' / 'CODICI.csv'
if csv_path.exists():
    with open(csv_path, encoding='utf-8-sig', newline='') as f:
        for r in csv.DictReader(f, delimiter=';'):
            catalogo[r['Cartella'].replace('\\', '/')] = r
            righe_cat.append(r)
else:
    avviso('CODICI.csv non trovato: il catalogo non entra nella mappa')

parole = []   # (parola, destinazione, nota)
pc = CARTELLA_MP / 'parole_chiave.csv'
if pc.exists():
    with open(pc, encoding='utf-8-sig', newline='') as f:
        for r in csv.DictReader(f, delimiter=';'):
            if r.get('Parola') and r.get('Destinazione'):
                if any(x[0] == r['Parola'].strip().lower() for x in parole):   # un sinonimo = un solo menu (regola 4.6.16)
                    avviso('parole_chiave.csv: sinonimo doppio "%s"' % r['Parola'])
                    continue
                parole.append((r['Parola'].strip().lower(), r['Destinazione'].strip(), (r.get('Nota') or '').strip()))

def colore(rel):
    m = re.match(r'^(\d\d)_', rel.split('/')[0]) if rel else None
    return COLORI.get(m.group(1), '#4F4F4F') if m else COLORE_SERVIZI

# ------------------------------------------------------------------ nodi dei livelli
nodi = {}      # id -> nodo
ordine = []    # nodi in ordine di visita
top_ids = []   # id dei progetti di primo livello (menu generale, prima di SERVIZI)

def file_livello(d, tipo):
    """TODO o DONE di una cartella: TODO.md nella radice, TODO_<cartella>.md nei livelli (un solo CLAUDE.md, nella radice: 2026-12-15)."""
    return d / ('%s.md' % tipo) if d == RADICE else d / ('%s_%s.md' % (tipo, d.name))

def unici(dirp, prefisso):
    """File <prefisso>.md e .MD della cartella, una volta sola: su Windows glob('*.md') e glob('*.MD') trovano gli stessi
    file (il disco non distingue le maiuscole) e la scheda compariva due volte (corretto il 2026-12-18)."""
    visti, uscita = set(), []
    for f in sorted(dirp.glob(prefisso + '.md')) + sorted(dirp.glob(prefisso + '.MD')):
        chiave = str(f).lower()
        if chiave not in visti:
            visti.add(chiave); uscita.append(f)
    return uscita

def documenti(dirp, rel):
    docs = []
    if rel == '98_TARGET':   # build di Cargo: nessun .md proprio, la spiegazione sta in 97_REGOLE\REGOLE.md, capitolo 2 PROCESSO
        t = sezione(leggi(RADICE / '97_REGOLE' / 'REGOLE.md'), '98_TARGET')
        return [['RUOLO', md(t)]] if t else docs
    def aggiungi(nome, file):
        if file.exists(): docs.append([nome, md(leggi(file))])
    if rel.split('/')[0] == '97_REGOLE' and '/' not in rel:
        for f in sorted(dirp.glob('*.md')): aggiungi(f.stem, f)
    else:
        # guida alla costruzione del progetto (PROGETTO_<COD>.md, per esempio 05_COND\\PROGETTO_COND.md): prima scheda,
        # per seguirla passo per passo (richiesta dell'utente, 2026-12-18)
        for f in unici(dirp, 'PROGETTO_*'): aggiungi('GUIDA PROGETTO', f)
        aggiungi('TODO', file_livello(dirp, 'TODO')); aggiungi('DONE', file_livello(dirp, 'DONE'))
        for f in unici(dirp, 'README_*'): aggiungi('README', f)
        for f in sorted(dirp.glob('CODICI_*.MD')): aggiungi('CODICI', f)
    return docs

def sottocartelle(dirp, rel):
    if rel == '':
        return sorted(d for d in dirp.iterdir() if d.is_dir() and re.match(r'^\d\d_', d.name) and d.name not in ESCLUSE_TOP and d.name not in NASCOSTE)
    if re.match(r'^\d\d_', rel.split('/')[0]):
        return sorted(d for d in dirp.iterdir() if d.is_dir() and re.match(r'^\d\d_[A-Z0-9]{3,4}$', d.name) and d.name not in NASCOSTE)
    return []

def titoli(dirp, rel):
    nome = rel.split('/')[-1]
    riga = catalogo.get(rel)
    nodi[rel] = {'t': nome, 'd': riga['NomeEsteso'] if riga else DESC_TOP.get(nome, '')}
    for d in sottocartelle(dirp, rel):
        titoli(d, d.name if rel == '' else rel + '/' + d.name)

def scheda(dirp, rel, riga, figli):
    h = ['<p class="perc">%s</p>' % html.escape(str(dirp)), '<p><a href="%s" target="_blank">apri la cartella</a></p>' % file_url(dirp)]
    if riga:
        h.append('<table><tbody>')
        for k in ('Codice', 'Livello', 'IdPadre', 'Profondita', 'NomeEsteso', 'Cartella', 'Crate', 'DatabaseAccess', 'Stato'):
            h.append('<tr><th>%s</th><td>%s</td></tr>' % (k, html.escape(riga.get(k, '') or '-')))
        h.append('</tbody></table><p>Prefisso oggetti Access: <code>P%s_%s_</code></p>' % (riga['Livello'], riga['Codice']))
    if figli:
        h.append('<h3>Contiene</h3><ul>')
        for fid in figli:
            h.append('<li><a href="#%s">%s</a> <span class="mut">%s</span></li>' % (fid, html.escape(nodi[fid]['t']), html.escape(nodi[fid]['d'])))
        h.append('</ul>')
    else:
        h.append('<p class="mut">Nessuna cartella contenuta.</p>')
    fl = sorted(p.name for p in dirp.iterdir() if p.is_file() and not p.name.upper().startswith('MAPPE'))[:40]
    if fl: h.append('<h3>File</h3><p class="mut">%s</p>' % html.escape('  '.join(fl)))
    return '\n'.join(h)

def nome_scheda(titolo, massimo=34):
    """Nome breve di una scheda della guida: il titolo '### ' senza segni markdown, accorciato (va anche nel link #...@scheda)."""
    t = re.sub(r'[`*@~]', '', titolo).strip()
    return t if len(t) <= massimo else t[:massimo - 1].rstrip() + '…'

def guida_in_pagine(dirp, rel):
    """Guida alla costruzione PROGETTO_<COD>.md divisa in pagine (richiesta dell'utente, 2026-12-20, regola 2.8.8): sotto il
    livello un menu GUIDA PROGETTO con la griglia delle sezioni; ogni sezione '## ' è una pagina del menu, con la griglia
    delle sue parti e una scheda per ogni '### '. Restituisce l'id del menu (o None) e aggiunge i nodi a `ordine` e `nodi`.
    I nodi sono 'virtuali' (virt): non sono cartelle, quindi non entrano negli indici TODO e DONE né nella tabella dei menu."""
    f = next(iter(unici(dirp, 'PROGETTO_*')), None)
    if f is None: return None
    t = leggi(f).replace('\r\n', '\n')
    sezioni = [(m.group(1).strip(), m.group(2)) for m in re.finditer(r'(?ms)^## ([^\n]*)\n(.*?)(?=^## |\Z)', t)]
    if not sezioni: return None
    gid = rel + '/GUIDA'
    def nodo_virt(nid, titolo, desc, s, docs, figli):
        nodi[nid] = {'t': titolo, 'd': desc}
        n = {'id': nid, 't': titolo, 'd': desc, 'c': colore(rel), 'tipo': 'livello', 'f': figli, 'docs': docs,
             'stato': '', 'crate': '', 'p': str(dirp), 'virt': True, 's': s}
        ordine.append(n)
    righe_griglia, figli = [], []
    for k, (tit, corpo) in enumerate(sezioni, 1):
        sid = '%s/%02d' % (gid, k)
        parti = [(m.group(1).strip(), m.group(2)) for m in re.finditer(r'(?ms)^### ([^\n]*)\n(.*?)(?=^### |\Z)', corpo)]
        testa = re.split(r'(?m)^### ', corpo, maxsplit=1)[0]
        docs = [[nome_scheda(pt), md('### ' + pt + '\n' + pc)] for pt, pc in parti]
        s = md(testa)
        if parti:
            s += '<h3>Pagine di questa sezione</h3><table><thead><tr><th>N.</th><th>Scheda</th></tr></thead><tbody>%s</tbody></table>' % ''.join(
                '<tr><td>%d</td><td><a href="#%s@%s">%s</a></td></tr>' % (j, sid, html.escape(d[0]), inline(pt)) for j, ((pt, _), d) in enumerate(zip(parti, docs), 1))
        nodo_virt(sid, re.sub(r'[`*]', '', tit), '', s, docs, [])
        figli.append(sid)
        righe_griglia.append('<tr><td>%02d</td><td><a href="#%s"><b>%s</b></a></td><td>%s</td></tr>' % (
            k, sid, inline(tit), ' &middot; '.join('<a href="#%s@%s">%s</a>' % (sid, html.escape(d[0]), html.escape(d[0])) for d in docs) or '<span class="mut">una pagina</span>'))
    intro = t.split('\n## ', 1)[0] if not t.startswith('## ') else ''
    s = ('<p class="mut">Guida <code>%s</code> divisa in pagine: a sinistra una voce per sezione, in ogni pagina una scheda per parte. '
         'Tutta la guida in una pagina sola: scheda <a href="#%s@GUIDA PROGETTO">GUIDA PROGETTO</a> del livello. Si modifica solo il file <code>.md</code>.</p>' % (html.escape(f.name), rel)
         + md(intro) + '<h3>Griglia della guida</h3><table><thead><tr><th>N.</th><th>Sezione (pagina)</th><th>Schede</th></tr></thead><tbody>%s</tbody></table>' % ''.join(righe_griglia))
    nodo_virt(gid, 'GUIDA PROGETTO', f.stem, s, [], figli)
    return gid

def menu_in_mappa(dirp, rel):
    """Micro-menu del livello dal suo MENU.csv: le funzioni e le stampe proprie del livello (e dei suoi micro). Richiesta
    dell'utente (2026-12-20): funzioni e stampe in un solo posto (il file MENU.csv), lette sia dalla barra del programma
    (caselle combinate ⚙ Funzioni e 🖶 Stampe) sia dalla mappa. Crea un nodo virtuale MICRO-MENU con la griglia delle voci
    spiegate; restituisce il suo id, o None se non c'è MENU.csv. Si modifica solo il file MENU.csv (regola 2.8, 3.8)."""
    f = dirp / 'MENU.csv'
    if not f.is_file(): return None
    righe = [r for r in leggi(f).replace('\r\n', '\n').split('\n') if r.strip()]
    funzioni, stampe = [], []
    for r in righe[1:]:
        campi = r.split(';')
        if len(campi) < 3: continue
        tipo, codice, titolo = campi[0].strip().upper(), campi[1].strip(), campi[2].strip()
        aiuto = campi[3].strip() if len(campi) > 3 else ''
        if not codice or not titolo: continue
        if tipo == 'FUNZIONE': funzioni.append((codice, titolo, aiuto))
        elif tipo == 'STAMPA': stampe.append((codice, titolo, aiuto))
    if not funzioni and not stampe: return None
    mid = rel + '/MENU'
    def griglia(voci, intest):
        if not voci: return ''
        corpo = ''.join('<tr><td><b>%s</b></td><td><code>%s</code></td><td>%s</td></tr>' % (
            inline(t), html.escape(c), inline(a)) for c, t, a in voci)
        return ('<h3>%s</h3><table><thead><tr><th>Voce</th><th>Codice</th><th>A cosa serve</th></tr></thead><tbody>%s</tbody></table>' % (intest, corpo))
    s = ('<p class="mut">Menu del livello dal file <code>MENU.csv</code>: nel programma generale diventano le caselle combinate '
         '<b>&#9881; Funzioni</b> e <b>&#128438; Stampe</b> nella barra in alto, quando scegli questo livello o un suo micro. '
         'Si modifica solo il file <code>MENU.csv</code> (un solo posto).</p>' + griglia(funzioni, '&#9881; Funzioni') + griglia(stampe, '&#128438; Stampe'))
    nodi[mid] = {'t': 'MICRO-MENU', 'd': 'funzioni e stampe del livello'}
    ordine.append({'id': mid, 't': 'MICRO-MENU', 'd': 'funzioni e stampe del livello', 'c': colore(rel), 'tipo': 'livello',
                   'f': [], 'docs': [], 'stato': '', 'crate': '', 'p': str(dirp), 'virt': True, 's': s})
    return mid

def costruisci(dirp, rel):
    guida = guida_in_pagine(dirp, rel) if rel else None
    menu_m = menu_in_mappa(dirp, rel) if rel else None
    figli = [costruisci(d, d.name if rel == '' else rel + '/' + d.name) for d in sottocartelle(dirp, rel)]
    if menu_m: figli.insert(0, {'id': menu_m})
    if guida: figli.insert(0, {'id': guida})
    riga = catalogo.get(rel)
    nodo = {'id': rel, 't': rel.split('/')[-1], 'd': nodi[rel]['d'], 'c': colore(rel), 'tipo': 'livello',
            'f': [f['id'] for f in figli], 'docs': documenti(dirp, rel), 'stato': (riga['Stato'] if riga else ''),
            'crate': (riga['Crate'] if riga else ''), 'p': str(dirp)}
    nodo['s'] = scheda(dirp, rel, riga, nodo['f'])
    ordine.append(nodo)
    return nodo

for d in sottocartelle(RADICE, ''):
    titoli(d, d.name)
for d in sottocartelle(RADICE, ''):
    top_ids.append(costruisci(d, d.name)['id'])
byid = {n['id']: n for n in ordine}
log('livelli e micro nella mappa: %d (progetti di primo livello: %d)' % (len(ordine), len(top_ids)))

# ------------------------------------------------------------------ pagine dei SERVIZI (solo nel generale)
def pagina_riga(rif, titolo, f):
    return (rif, titolo, f)

def tabella_urgenti():
    """Voci dei TODO con [SCADE ...] o [URGENTE] di tutti i livelli, dalla più urgente (regola 2.5.5)."""
    voci = [v for v in TODO_ACCESI.raccogli() if v['gruppo'] != 'attivo']
    h = ['<h3>Scadenze e urgenze (al %s)</h3>' % datetime.date.today().strftime('%d/%m/%Y')]
    if not voci:
        return h + ['<p class="mut">Nessuna. Si segna all\'inizio di una voce del TODO: <code>[SCADE AAAA-MM-GG]</code> o <code>[URGENTE]</code>.</p>']
    titoli_gruppi = dict(TODO_ACCESI.GRUPPI)
    h.append('<table><thead><tr><th>Urgenza</th><th>Scadenza</th><th>Livello</th><th>Attività</th></tr></thead><tbody>')
    for v in voci:
        rif = '_s_todo' if v['livello'] == TODO_ACCESI.GENERALE else v['livello'] + '@TODO'
        h.append('<tr><td>%s</td><td>%s</td><td><a href="#%s">%s</a></td><td>%s</td></tr>' % (
            titoli_gruppi[v['gruppo']], TODO_ACCESI.quando(v), rif, html.escape(v['livello']), inline(v['testo'])))
    return h + ['</tbody></table>']

def indice_todo():
    h = ['<p>Attività in corso e prossimo passo di ogni livello (da <code>TODO.md</code> e <code>TODO_&lt;cartella&gt;.md</code>).</p>',
         *tabella_urgenti(), '<h3>Tutti i livelli</h3>',
         '<table><thead><tr><th>Livello</th><th>Attive</th><th>Prossimo da fare</th></tr></thead><tbody>']
    elenco = [('_s_todo', 'RUST_PROJECT (generale)', RADICE)] + [(n['id'] + '@TODO', n['t'], Path(n['p'])) for n in ordine if not n.get('virt')]
    for rif, titolo, d in elenco:
        f = file_livello(d, 'TODO')
        if not f.exists(): continue
        t = leggi(f)
        att = [x.strip()[2:].strip() for x in sezione(t, 'ATTIVE').split('\n') if x.strip().startswith('- ')]
        att = [a for a in att if not a.lower().startswith('nessun')]
        nxt = ''
        for x in sezione(t, 'TODO').split('\n'):
            if re.match(r'^\s*\d+\.\s', x): nxt = re.sub(r'^\s*\d+\.\s*', '', x); break
        h.append('<tr><td><a href="#%s">%s</a></td><td>%s</td><td>%s</td></tr>' % (rif, html.escape(titolo),
                 '<br>'.join(inline(a) for a in att) or '<span class="mut">nessuna</span>', inline(nxt)))
    return '\n'.join(h + ['</tbody></table>'])

def indice_done():
    h = ['<p>Ultime voci di <code>DONE.md</code> e <code>DONE_&lt;cartella&gt;.md</code> di ogni livello.</p>']
    elenco = [('_s_done', 'RUST_PROJECT (generale)', RADICE)] + [(n['id'] + '@DONE', n['t'], Path(n['p'])) for n in ordine if not n.get('virt')]
    for rif, titolo, d in elenco:
        f = file_livello(d, 'DONE')
        if not f.exists(): continue
        righe = leggi(f).replace('\r\n', '\n').split('\n')
        # DONE per argomento (radice): le voci sono i titoli con la data, le piu' nuove per prime in tutto il file
        datate = [(m.group(1), x) for x in righe for m in [re.match(r'^#{2,3} .*\((\d{4}-\d{2}-\d{2})\)', x)] if m]
        if any(x.startswith('### ') for _d, x in datate):
            voci = [x for _d, x in sorted(datate, key=lambda d: d[0], reverse=True)][:6]
        else:
            voci = [x for x in righe if x.startswith('## ') or re.match(r'^- \d{4}-', x)][:6]
        if voci:
            h.append('<h3><a href="#%s">%s</a></h3><ul>%s</ul>' % (rif, html.escape(titolo), ''.join('<li>%s</li>' % inline(re.sub(r'^(#{2,3} |- )', '', v)) for v in voci)))
    return '\n'.join(h)

def pannello_catalogo():
    h = ['<p>Fonte: <code>03_CODICI\\CODICI.csv</code>. Identità = (livello, codice).</p><table><thead><tr><th>Codice</th><th>Liv.</th><th>Padre</th><th>Nome</th><th>Cartella</th><th>Crate</th><th>Repository GitHub</th><th>Stato</th></tr></thead><tbody>']
    for r in righe_cat:
        cid = r['Cartella'].replace('\\', '/')
        link = ('<a href="#%s">%s</a>' % (cid, r['Codice'])) if cid in byid else r['Codice'] + ' <span class="mut">(cartella da creare)</span>'
        h.append('<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td><code>%s</code></td><td><code>%s</code></td><td>%s</td><td>%s</td></tr>' % (
            link, r['Livello'], r['IdPadre'] or '-', html.escape(r['NomeEsteso']), html.escape(r['Cartella']), r['Crate'], repo_di(r), r['Stato']))
    return '\n'.join(h + ['</tbody></table>'])

def nome_su_github(r):
    """Nome della repository di un macro: RUST_<livello>_<codice>; 94_CRAT ha un trattino finale (regola 7.5.6)."""
    nome = 'RUST_%s_%s' % (r['Livello'], r['Codice'])
    return nome + '-' if nome == 'RUST_94_CRAT' else nome

def repo_di(r):
    # repository GitHub di una riga del catalogo: un macro ha la sua, un micro sta dentro quella del suo macro (decisione del 2026-12-16)
    if not r['IdPadre']: return '<code>%s</code>' % nome_su_github(r)
    mac = next((x for x in righe_cat if x['Cartella'] == r['Cartella'].split('\\')[0]), None)
    return ('dentro <code>RUST_%s_%s</code>' % (mac['Livello'], mac['Codice'])) if mac else '-'

SERVIZI_REPO = ['01_MAPPE', '03_CODICI', '95_HASH']   # repository di servizio fuori dal catalogo (97_REGOLE\REGOLE.md, regola 2.1 Git)

def origin_di(cartella):
    # indirizzo di origin letto da .git/config della cartella (sola lettura); '' se non c'e' la repository o il remote
    cfg = RADICE / cartella / '.git' / 'config' if cartella else RADICE / '.git' / 'config'
    if not cfg.exists(): return None
    m = re.search(r'\[remote "origin"\][^\[]*?url\s*=\s*(\S+)', cfg.read_text(encoding='utf-8', errors='replace'))
    return m.group(1) if m else ''

# repository PRIVATE per intero (97_REGOLE\\REGOLE.md, regola 6.3; decisione dell'utente del 2026-12-19:
# i dati SQLite stanno in RUST_50_SQLI, privata, invece che in una repository a parte)
REPO_PRIVATE = {'RUST_PROJECT', 'RUST_10_CLN', 'RUST_50_SQLI', 'RUST_94_CRAT-'}

# attività in sintesi delle repository fuori dal catalogo dei codici (le altre la prendono da NomeEsteso)
ATTIVITA_REPO = {'': 'Radice: regole, navigatore, script BAT, TODO e DONE', '01_MAPPE': 'Generatore delle mappe HTML e sinonimi',
                 '03_CODICI': 'Catalogo dei codici e degli oggetti Access', '95_HASH': 'Impronta dei file, per controllare la copia in ufficio',
                 '99_PROG': 'Programma generale e consegna al cliente'}

def repository_fuori():
    """Repository delle path da lavorare fuori da RUST_PROJECT (utente, 2026-12-27): righe (N., path, attività, origin).
    Si leggono dalla tabella `| N. | PATH |` di CLAUDE.md; conta solo una cartella con il suo .git e un origin."""
    fuori = []
    for r in re.findall(r'^\| (\d+) \| `([A-Za-z]:\\[^`]+)` \| (.*?) \| ', leggi(RADICE / 'CLAUDE.md'), re.M):
        cartella = Path(r[1])
        if cartella == RADICE or RADICE in cartella.parents:
            continue
        o = origin_di(cartella)   # con un percorso assoluto RADICE / cartella è la cartella stessa
        if o:
            fuori.append((int(r[0]), r[1], re.sub(r'\*\*|`', '', r[2].split('**In corso')[0]).strip().rstrip('.'), o))
    return fuori

def scrivi_repository_md():
    """Griglia delle repository su GitHub in REPOSITORY_GITHUB.md della radice (richiesta dell'utente, 2026-12-19; griglia
    dal 2026-12-24): NRO (il livello, 0 = radice), CODICE, HTTPS (origin letto dai .git), VISIBILITA, ATTIVITA. Un macro del
    catalogo senza .git compare come DA CREARE. File generato: si riscrive solo se cambia.
    In fondo le repository delle path fuori da RUST_PROJECT, con NRO = 100 + il numero della path.
    Restituisce le righe (nro, codice, cartella, nome, indirizzo, visibilità, attività, path)."""
    macro = {r['Cartella']: r for r in righe_cat if not r['IdPadre']}
    righe = []
    for c in [''] + sorted(x.name for x in RADICE.iterdir() if x.is_dir()):
        o = origin_di(c)
        if not o and c not in macro:
            continue
        nome = re.sub(r'\.git$', '', o.rstrip('/').split('/')[-1]) if o else nome_su_github(macro[c])
        righe.append((int(c[:2]) if c else 0, c[3:] if c else 'RADICE', c, nome, o or '',
                      'DA CREARE' if not o else 'PRIVATA' if nome in REPO_PRIVATE else 'pubblica',
                      ATTIVITA_REPO.get(c) or macro[c]['NomeEsteso'], str(RADICE / c) if c else str(RADICE)))
    for n, path, att, o in repository_fuori():
        nome = re.sub(r'\.git$', '', o.rstrip('/').split('/')[-1])
        righe.append((100 + n, Path(path).name, '', nome, o, 'PRIVATA' if nome in REPO_PRIVATE else 'pubblica', att, path))
    righe.sort()
    pagina = lambda o: re.sub(r'\.git$', '', o)
    testo = '\r\n'.join(['# REPOSITORY SU GITHUB', '',
        'File generato da `01_MAPPE\\genera_mappe.py` a ogni rigenerazione della mappa: non si modifica a mano.',
        'NRO = numero del livello (0 = radice); da 101 in poi le path fuori da `RUST_PROJECT`, 100 + il numero di `/my_path`. Indirizzo di `origin` letto dai `.git` locali (regola 2.1 Git); clic = pagina su GitHub (le private solo con il proprio accesso).',
        'Chiave di ricerca: **`apri elenco repository`**; in Sublime: `$Elenco$Repository`. Nel browser: mappa generale, SERVIZI > NOMI CERTI.',
        'codice----->$Repository$github_$Elenco$Repository_(questo è l\'elenco repository)', '',
        '| NRO | CODICE | HTTPS | VISIBILITÀ | ATTIVITÀ | PATH |', '|---:|---|---|---|---|---|']
        + ['| %d | %s | %s | %s | %s | `%s` |' % (n, cod, '[%s](%s)' % (pagina(o), pagina(o)) if o else nome + ' (non ancora su GitHub)', vis, att, path)
           for n, cod, _c, nome, o, vis, att, path in righe]
        + ['', '**Per aprire questa tabella:** `apri elenco repository` · `apri file .git` · `apri elenco file .git`', ''])
    f = RADICE / 'REPOSITORY_GITHUB.md'
    if not f.exists() or f.read_bytes().decode('utf-8') != testo:
        f.write_text(testo, encoding='utf-8', newline='')
        print('Scritto %s' % f)
    return righe

def ignorati_da_git(rel):
    """Cio' che la repository della cartella `rel` ('.' = radice) tiene fuori da GitHub, letto da git:
    `git ls-files --others --ignored --exclude-standard --directory` (una cartella ignorata compare una volta sola,
    con '/' in fondo). Percorsi relativi alla radice del progetto, con '/'. Lista vuota se manca il .git."""
    import subprocess
    d = RADICE if rel == '.' else RADICE / rel
    if not (d / '.git').exists(): return []
    try:
        r = subprocess.run(['git', '-c', 'core.quotepath=false', '-C', str(d), 'ls-files', '--others', '--ignored',
                            '--exclude-standard', '--directory', '-z'], capture_output=True, timeout=60)
    except (OSError, subprocess.SubprocessError) as e:
        avviso('GIT: elenco degli ignorati di %s non letto (%s)' % (rel, e)); return []
    pref = '' if rel == '.' else rel.rstrip('/') + '/'
    return [pref + x for x in r.stdout.decode('utf-8', 'replace').split('\0') if x]

def tabella_visibilita(righe):
    """Tabella PUBBLICO / PRIVATO / ESCLUSO (richiesta dell'utente, 2026-12-18): per la radice, ogni servizio, ogni macro
    e ogni micro, la repository pubblica in cui va, l'eventuale repository privata e cosa resta solo sul PC.
    Gli esclusi si leggono da git (ignorati_da_git) e vanno alla cartella del catalogo piu' interna che li contiene;
    nessun testo scritto a mano, a parte l'elenco REPO_PRIVATE delle repository private."""
    repo_di = {}          # cartella (con /) -> repository pubblica
    for nome, _tipo, _cart, rel in righe: repo_di[rel] = nome
    cartelle = [('.', 'RUST_PROJECT', 'radice')] + [(c, 'RUST_' + c, 'servizio') for c in SERVIZI_REPO if (RADICE / c).exists()]
    for r in righe_cat:
        c = r['Cartella'].replace('\\', '/')
        macro = c.split('/')[0]
        nome_repo = repo_di.get(macro, '?')
        cartelle.append((c, nome_repo, 'micro' if r['IdPadre'] else 'macro'))
    cartelle_repo = {rel for _n, _t, _c, rel in righe}
    esclusi = {c: [] for c, _n, _t in cartelle}
    for rel in sorted(cartelle_repo):
        for x in ignorati_da_git(rel):
            if x.rstrip('/') in cartelle_repo or (RADICE / x.rstrip('/') / '.git').exists():
                continue   # una cartella con la sua repository (macro, servizio): non e' un'esclusione
            if rel == '.' and x.endswith('/') and '/' in x.rstrip('/'):
                x = x.split('/')[0] + '/'   # nella radice basta la cartella di primo livello (LOG/, non LOG/GIT/); i file restano interi
            dentro = max((c for c in esclusi if c == '.' or x.startswith(c + '/')), key=len)
            voce = x[len(dentro) + 1:] if dentro != '.' else x
            if voce not in esclusi[dentro]: esclusi[dentro].append(voce)
    cartelle.sort(key=lambda x: '' if x[0] == '.' else x[0])   # ogni micro sotto il suo macro
    h = ['<h3 id="h-pubblico-privato-escluso">Pubblico, privato, escluso</h3>',
         '<p>Per ogni cartella: in quale repository <b>pubblica</b> va su GitHub, se va in una repository <b>privata</b> '
         'e cosa resta <b>escluso</b>, solo sul PC (letto da git con <code>git ls-files --ignored</code> quando si genera la mappa: '
         'mostra i file che ci sono adesso). Regole: <code>97_REGOLE\\REGOLE.md</code>, regole 2.1 e 6.3.</p>',
         '<table><thead><tr><th>Cartella</th><th>Tipo</th><th>Pubblica</th><th>Privata</th><th>Esclusa (solo sul PC)</th></tr></thead><tbody>']
    for c, nome_repo, tipo in cartelle:
        privata = nome_repo in REPO_PRIVATE and tipo != 'micro'
        priv = ['<code>%s</code> (tutta la repository, dati compresi)' % html.escape(nome_repo)] if privata else []
        es = esclusi.get(c, [])
        # un file dentro una cartella gia' esclusa per intero non si ripete (LOG/ basta, non LOG/xxx.txt)
        es = [x for x in es if not ('/' in x.rstrip('/') and x.split('/')[0] + '/' in es)]
        mostra = ', '.join('<code>%s</code>' % html.escape(x) for x in es[:12]) + (' e altri %d' % (len(es) - 12) if len(es) > 12 else '')
        rientro = 10 + 18 * c.count('/')
        h.append('<tr><td style="padding-left:%dpx"><code>%s</code></td><td>%s</td><td><code>%s</code></td><td>%s</td><td>%s</td></tr>' % (
            rientro, html.escape('RUST_PROJECT (radice)' if c == '.' else c), tipo, html.escape('-' if privata else nome_repo if tipo != 'micro' else nome_repo + ' (dentro)'),
            ', '.join(priv) or '-', mostra or '<span class="mut">niente</span>'))
    h.append('</tbody></table>')
    return ''.join(h)

def pagina_git():
    scrivi_repository_md()   # anche l'elenco in testo, REPOSITORY_GITHUB.md della radice
    # regole di git, file hash e salvataggi (scritte una sola volta in 97_REGOLE\REGOLE.md, capitolo 2 PROCESSO) + tabella delle repository con lo stato locale
    proc = leggi(RADICE / '97_REGOLE' / 'REGOLE.md')
    righe = [('RUST_PROJECT', 'radice', '.', '.')]
    righe += [('RUST_' + c, 'servizio', c, c) for c in SERVIZI_REPO if (RADICE / c).exists()]
    for r in righe_cat:
        if r['IdPadre']: continue   # i micro stanno nella repository del loro macro
        dentro = [x['Codice'] for x in righe_cat if x['Cartella'].startswith(r['Cartella'] + '\\')]
        righe.append((nome_su_github(r), 'macro' + (' (micro dentro: %s)' % ', '.join(dentro) if dentro else ''), r['Cartella'].replace('\\', '/'), r['Cartella'].replace('\\', '/')))
    t = ['<p>Una repository per ogni macro, con dentro i suoi micro (decisione del 2026-12-16), piu\' la radice e i servizi. Tutte si chiamano <code>RUST_...</code> (regola del prefisso). Lo stato qui sotto e\' letto dal disco quando si genera la mappa (<code>.git</code> presente, <code>origin</code> impostato), non dice se il push e\' stato fatto.</p>',
         '<table><thead><tr><th>Repository</th><th>Tipo</th><th>Cartella</th><th>Repository locale</th><th>origin</th></tr></thead><tbody>']
    n_loc = 0
    for nome, tipo, cart, rel in righe:
        o = origin_di('' if rel == '.' else rel)
        if o is None: loc, org = '<span class="mut">no (cartella da creare o senza git)</span>', '-'
        else:
            n_loc += 1; loc = 'si'; org = ('<code>%s</code>' % html.escape(o)) if o else '<span class="mut">non impostato</span>'
        t.append('<tr><td><code>%s</code></td><td>%s</td><td><code>%s</code></td><td>%s</td><td>%s</td></tr>' % (nome, tipo, html.escape(rel), loc, org))
    t.append('</tbody></table>')
    t.append('<p>Repository con <code>.git</code> locale: <b>%d</b> su %d.</p>' % (n_loc, len(righe)))
    t.append(tabella_visibilita(righe))
    corpo = ''.join(t)
    for titolo in ('Git', 'File hash di controllo', 'Salvataggi locali'):
        sez = sezione(proc, titolo) or ''
        corpo += '<h3>%s</h3>' % html.escape(titolo) + md(sez)
    return corpo

def tabella_menu(ids, prof=0):
    h = []
    for i in ids:
        n = byid[i]
        if n.get('virt'): continue   # pagine della guida: non sono menu di cartelle
        h.append('<tr><td style="padding-left:%dpx"><span class="pall" style="background:%s;display:inline-block"></span> <a href="#%s">%s</a></td><td>%s</td><td><code>%s</code></td><td>%s</td><td>%s</td></tr>' % (
            10 + prof * 18, n['c'], n['id'], html.escape(n['t']), html.escape(n['d']), n['crate'], n['stato'] or '', ' '.join('<a href="#%s@%s">%s</a>' % (n['id'], d[0], d[0]) for d in n['docs'])))
        h.append(tabella_menu(n['f'], prof + 1))
    return ''.join(h)

def pagina_claude():
    corpo = md(leggi(RADICE / 'CLAUDE.md')) if (RADICE / 'CLAUDE.md').exists() else '<p class="mut">CLAUDE.md non trovato.</p>'
    corpo += '<h2>Tabella dei menu</h2><p>Tutti i menu e sottomenu della mappa: clic sul nome per aprire, clic su una scheda per aprirla direttamente.</p>'
    corpo += '<table><thead><tr><th>Menu</th><th>Descrizione</th><th>Crate</th><th>Stato</th><th>Schede</th></tr></thead><tbody>%s</tbody></table>' % tabella_menu(top_ids)
    return corpo


MAX_RIGHE_AIUTO = 30   # righe massime dell'aiuto di una voce del navigatore (97_REGOLE\\REGOLE.md, regola 1.1, punto 8; 10 fino al 2026-12-17)

def pagina_navigatore():
    """Specifiche dei menu del navigatore, ricavate da BAT/NAVIGATORE.ps1 (nessuna copia a mano: si rigenera).
    Albero dei menu, tabelle per menu, raccordo voce -> file bat/script. Tutto dal codice dello script."""
    f = RADICE / 'BAT' / 'NAVIGATORE.ps1'
    if not f.exists():
        avviso('BAT\\NAVIGATORE.ps1 non trovato')
        return '<p class="mut">BAT\\NAVIGATORE.ps1 non trovato.</p>'
    testo_script = leggi(f)
    # l'elenco interno di CERCA (regola 1.5.6) deve conoscere ogni cartella del catalogo
    for c_ in catalogo:
        if ';%s;' % c_.replace('/', '\\') not in testo_script: avviso('NAVIGATORE: %s manca in $ElencoCerca (voce F CERCA, regola 1.5.6)' % c_)
    righe = testo_script.split('\n')
    conferma_si = bool(re.search(r'^\$ConfermaSI\s*=\s*\$true', testo_script, re.M))   # interruttore dello script
    def idx(pat, da=0):
        for i in range(da, len(righe)):
            if re.search(pat, righe[i]): return i
        return -1
    voce_re = re.compile(r"""\(Voce '([^']+)' (?:'((?:[^']|'')*)'|"([^"]*)")""")
    cond_map = [(r"\^\\d\\d_", 'solo nelle cartelle di livello (NN_...)'), (r'ContainsKey', 'solo se la cartella è nel catalogo'),
                (r'-ge 4', 'solo nei macro 04-09 e nel livello 96'), (r"GIT_\*\.BAT", 'solo se la cartella ha i bat GIT_*.BAT')]
    def cond_it(c):
        for pat, t in cond_map:
            if re.search(pat, c): return t
        return c
    def pulisci(t): return t.replace("''", "'").replace('($rel)', '').replace('$cod', '<COD>').strip()
    # ---- corpi delle funzioni (per seguire le chiamate Az-*, Menu-*)
    corpi = {}
    for m in re.finditer(r'(?ms)^function ([A-Za-z][\w-]*)[^\n]*\{\n(.*?)^\}', testo_script):
        corpi[m.group(1)] = m.group(2)
    GENERICHE = {'Esegui-Script', 'Esegui-Bat', 'Chiedi-SI', 'Voce', 'Sep', 'Macro', 'Torna'}
    def analizza(codice, visti=None):
        """File, programmi, conferma e log di un pezzo di codice, seguendo le funzioni richiamate."""
        visti = visti if visti is not None else set()
        r = {'file': [], 'prog': [], 'si': False, 'log': []}
        def aggiungi(chiave, valori):
            for v in valori:
                if v not in r[chiave]: r[chiave].append(v)
        for m in re.finditer(r"""['"]([\w\\.\-]+\.(?:ps1|bat|BAT|py))['"]""", codice):
            n = m.group(1)
            aggiungi('file', [n if '\\' in n else 'BAT\\' + n])
        if re.search(r'\bcargo (fmt|clippy|test|build)', codice): aggiungi('prog', ['cargo'])
        if re.search(r'\bgit status|& git\b', codice): aggiungi('prog', ['git'])
        if re.search(r'& python|\bpython\b', codice): aggiungi('prog', ['python'])
        if re.search(r'explorer\.exe', codice): aggiungi('prog', ['Esplora risorse'])
        if re.search(r'Start-Process \$url', codice): aggiungi('prog', ['browser'])
        if 'Chiedi-SI' in codice:
            # Chiedi-SI dopo "-and" = conferma solo in certi casi (per esempio solo in release): vale se il testo della voce lo dice
            r['si'] = 'cond' if re.search(r'-and\s+(?:-not\s*)?\(?\s*Chiedi-SI', codice) else True
        aggiungi('log', ['LOG\\' + x for x in re.findall(r"LOG\\([A-Z_]+)", codice)])
        for n in sorted(set(re.findall(r'\b((?:Az|Menu)-[A-Za-z]+)\b', codice))):   # ordine fisso: il file generato non cambia a ogni esecuzione
            if n in corpi and n not in visti and n not in GENERICHE:
                visti.add(n)
                sub = analizza(corpi[n], visti)
                aggiungi('file', sub['file']); aggiungi('prog', sub['prog']); aggiungi('log', sub['log'])
                r['si'] = r['si'] or sub['si']   # True batte 'cond'
        return r
    def stringa_ps(t): return t.replace("''", "'")
    def aiuto_da(n):
        """Aiuto della voce alla riga n (Con-Aiuto <voce> '<regola>' @( righe... ) oppure '<regola>' $Variabile):
        (regola, [righe]) oppure None se la voce non ha aiuto (97_REGOLE\\REGOLE.md, regola 1.1, punto 8)."""
        r = righe[n].rstrip()
        if 'Con-Aiuto' not in r: return None
        m = re.search(r"\) '((?:[^']|'')*)' (?:@\($|\$(\w+)\)+$)", r)
        if not m: return None
        if m.group(2):   # righe in una variabile: $Nome = @( ... ) fuori dalla voce
            i = idx(r'^\$%s = @\($' % re.escape(m.group(2)))
            corpo, fine = (righe[i + 1:], r'^\)\s*$') if i >= 0 else ([], '')
        else:
            corpo, fine = righe[n + 1:], None
        out = []
        for x in corpo:
            x = x.rstrip()
            if fine and re.match(fine, x): break
            # una o piu' stringhe sulla stessa riga, separate da virgole; la riga che finisce con ) chiude l'elenco
            if not re.match(r"^\s*'(?:[^']|'')*'(?:\s*,\s*'(?:[^']|'')*')*\s*(,|\)+)?$", x): break
            out += [stringa_ps(t) for t in re.findall(r"'((?:[^']|'')*)'", x)]
            if x.endswith(')'): break
        return (stringa_ps(m.group(1)), out)
    aiuti = {}   # (menu, tasto) -> (regola, righe) oppure None
    def leggi_voci(a, b, menu=''):
        out, pila = [], []   # pila: (rientro, condizione) dei blocchi if aperti, anche uno dentro l'altro
        for n in range(a, b):
            r = righe[n]
            mi = re.match(r'^(\s+)if \((.+)\) \{\s*$', r)
            if mi: pila.append((mi.group(1), cond_it(mi.group(2)))); continue
            mc = re.match(r'^(\s+)\}\s*$', r)
            if mc and pila and pila[-1][0] == mc.group(1): pila.pop(); continue
            m = voce_re.search(r)
            if not m: continue
            ci = re.match(r'^\s*if \((.*)\) \{ \$v\.Add', r)
            txt = pulisci(m.group(2) if m.group(2) is not None else m.group(3))
            an = analizza(r)
            if an['si'] == 'cond': an['si'] = bool(re.search(r'chiede SI', txt, re.I))
            out.append((m.group(1), txt, cond_it(ci.group(1)) if ci else (pila[-1][1] if pila else ''), an))
            aiuti[(menu, m.group(1))] = aiuto_da(n)
        return out
    def nota(an):
        """Riassunto sintetico: file, programmi, conferma, log (da mostrare accanto alla voce)."""
        p = []
        if an['file']: p.append('file: ' + ', '.join('<code>%s</code>' % html.escape(x) for x in an['file']))
        if an['prog']: p.append('usa: ' + ', '.join(html.escape(x) for x in an['prog']))
        if an['si']: p.append('<b>chiede SI</b>' if conferma_si else 'conferma SI prevista (disattivata)')
        if an['log']: p.append('log: ' + ', '.join('<code>%s</code>' % html.escape(x) for x in an['log']))
        return ' · '.join(p)
    def tabella(voci, intest=('Tasto', 'Cosa fa', 'Quando compare')):
        h = ['<table><thead><tr><th>%s</th><th>%s</th><th>%s</th></tr></thead><tbody>' % intest]
        for v in voci:
            k, t, c = v[:3]
            h.append('<tr><td><code>%s</code></td><td>%s</td><td>%s</td></tr>' % (html.escape(k), html.escape(t), html.escape(c) or '<span class="mut">sempre</span>'))
        return ''.join(h) + '</tbody></table>'
    def riga_con(pat):
        for r in righe:
            if re.search(pat, r):
                m = re.search(r'"([^"]*)"', r)
                if m: return m.group(1).replace('$su$giu', '↑↓').strip()
        return ''
    # ---- menu principale
    a = idx(r'^function Voci-Radice'); b = idx(r'^\}', a)
    principale = []
    for n in range(a, b):
        m = re.search(r"\(Macro '([^']+)' '([^']*)'", righe[n]) or re.search(r"Chiave = '([A-Z])'; Testo = '([^']*)'", righe[n])
        if m and m.group(1) != 'Q':
            principale.append((m.group(1), pulisci(m.group(2)), ''))
            aiuti[('menu', m.group(1))] = aiuto_da(n)
    rapide = leggi_voci(a, b, 'rapida')   # azioni a una lettera nel menu principale (Voce ... in Voci-Radice)
    # ---- sottomenu: un blocco  'X' { ... }  per ogni lettera in Voci-Macro
    a = idx(r'^function Voci-Macro'); b = idx(r'^\}', a)
    sotto, corr = {}, None
    for n in range(a, b):
        mc = re.match(r"^\s{8}'([A-Z])' \{\s*$", righe[n])
        if mc: corr = mc.group(1); ini = n + 1; continue
        if corr and re.match(r'^\s{8}\}\s*$', righe[n]): sotto[corr] = leggi_voci(ini, n, corr); corr = None
    # ---- menu dentro una cartella
    ini = idx(r"Sep 'AZIONI SU QUESTA"); fin = idx(r"Sep 'CARTELLE CONTENUTE", ini)
    cartella = leggi_voci(ini, fin, 'cartella')
    # ---- sottomenu SALVA CARTELLE: testo da Write-Host, azione dallo switch
    a = idx(r'^function Menu-Salva'); b = idx(r'^\}', a)
    salva = []
    for r in righe[a:b]:
        if 'Write-Host' not in r or '[' not in r: continue
        for m in re.finditer(r"\[([A-Z0-9])\]\s+(.*?)(?=\s{2,}\[[A-Z0-9]\]|'|$)", r):
            salva.append([m.group(1), m.group(2).strip(), '', analizza('')])
    azioni_salva = {m.group(1): m.group(2) for m in re.finditer(r"'\^([A-Z])\$' \{ \$azione = \{ (.*?) \}; \$testo", testo_script)}
    for v in salva: v[3] = analizza(azioni_salva.get(v[0], ''))
    salva = [tuple(v) for v in salva]
    titoli = {k: t.split(':')[0] for k, t, _ in principale}

    h = ['<p>Specifiche d\'uso dei menu del navigatore (<code>NAVIGATORE_RUST.bat</code> nella cartella madre; per aprire questa mappa: azione rapida <b>M</b> o menu <b>P</b>, voce <b>1</b>). '
         '<b>Pagina generata</b> da <code>BAT\\NAVIGATORE.ps1</code> e dalla cartella <code>BAT</code>: una voce nuova nello script compare qui alla rigenerazione (la voce <b>M</b> del navigatore rigenera da sola quando lo script è più recente). '
         'Regole e spiegazioni (a cosa serve ogni voce, debug e release, avvio del programma generale): <a href="#97_REGOLE@NAVIGATORE">97_REGOLE &rsaquo; NAVIGATORE</a>, '
         'in particolare <a href="#97_REGOLE@NAVIGATORE~avvio-del-programma-generale-e-dei-micro">avvio del programma generale e dei micro</a>.</p>',
         '<p>Il navigatore ha un <b>menu principale</b> con una lettera per menu (maiuscola o minuscola) e, dentro ogni menu, un <b>sottomenu</b> con voci numerate. '
         'Si naviga con le frecce e Invio, oppure con il tasto della voce. <b>ESC</b>, <code>0</code> o la voce finale <b>ESCI</b> tornano al menu principale. '
         '' + ('Una voce che cambia dati o scrive fuori dal progetto chiede prima <code>SI</code>.' if conferma_si else '<b>Nei menu basta scegliere la voce e premere Invio</b>: la conferma <code>SI</code> è disattivata (interruttore <code>$ConfermaSI</code> all\'inizio di <code>NAVIGATORE.ps1</code>; con <code>$true</code> le voci che modificano file la richiedono).') + '</p>']
    # ---- 1. albero (chiuso all'apertura)
    def elenco(voci):
        li = []
        for v in voci:
            k, t, c, an = v
            extra = nota(an)
            li.append('<li><code>%s</code> %s%s%s</li>' % (html.escape(k), html.escape(t),
                      (' <span class="mut">(%s)</span>' % html.escape(c)) if c else '',
                      (' <br><span class="mut">%s</span>' % extra) if extra else ''))
        return '<ul>' + ''.join(li) + '</ul>'
    h.append('<h2>Albero dei menu</h2><p class="mut">Clic su un menu per aprirlo. Per ogni voce: cosa fa, quando compare, quali file bat/script usa, quali programmi, se prevede la conferma <b>SI</b>, dove scrive il log.</p>')
    h.append('<details><summary><b>MENU PRINCIPALE</b> <span class="mut">%s</span></summary><div style="margin-left:18px">' % html.escape(riga_con(r'Invio apre il menu')))
    h.append('<details><summary><b>AZIONI RAPIDE</b> <span class="mut">una lettera, senza sottomenu</span></summary><div style="margin-left:18px">%s</div></details>' % elenco(rapide))
    for k, t, _ in principale:
        if k in sotto:
            voci = [v for v in sotto[k] if v[0] != '0']
            extra = ''
            if k == 'S':
                extra = '<details><summary>sottomenu della voce 1: SALVA CARTELLE <span class="mut">%s</span></summary>%s</details>' % (html.escape(riga_con(r'Spazio spunta   G salva')), elenco(salva))
            h.append('<details><summary><code>%s</code> <b>%s</b> <span class="mut">%s</span></summary><div style="margin-left:18px">%s%s</div></details>' % (
                html.escape(k), html.escape(titoli.get(k, '')), html.escape(t.split(':', 1)[-1].strip()), elenco(voci), extra))
        elif k == 'L':
            h.append('<details><summary><code>L</code> <b>LIVELLI E CARTELLE</b> <span class="mut">%s</span></summary><div style="margin-left:18px">'
                     '<p>Elenco delle cartelle di livello (01, 02, 03 ...); Invio apre una cartella e mostra le sue cartelle contenute. In ogni cartella compaiono queste voci:</p>%s</div></details>' % (
                         html.escape(riga_con(r'ESC su di un livello')), elenco(cartella)))
        else:
            h.append('<p><code>%s</code> %s</p>' % (html.escape(k), html.escape(t)))
    h.append('</div></details>')
    # ---- 2. tabelle per menu
    h.append('<h2>Menu principale</h2><p class="mut">%s</p>' % html.escape(riga_con(r'Invio apre il menu')))
    h.append('<h3>Azioni rapide (una lettera)</h3>' + tabella(rapide))
    h.append('<h3>Menu con sottomenu</h3>' + tabella(principale, ('Lettera', 'Menu', '')))
    for k in [x[0] for x in principale if x[0] in sotto]:
        h.append('<h2>Menu %s - %s</h2>' % (html.escape(k), html.escape(titoli.get(k, ''))))
        h.append(tabella([v for v in sotto[k] if v[0] != '0']))
    h.append('<p class="mut">%s</p>' % html.escape(riga_con(r'Invio esegue   numero')))
    h += ['<h2>Menu L - dentro una cartella (livello o micro)</h2><p class="mut">%s</p>' % html.escape(riga_con(r'ESC su di un livello')), tabella(cartella)]
    h += ['<h2>Menu S, voce 1 - SALVA CARTELLE</h2><p class="mut">%s</p>' % html.escape(riga_con(r'Spazio spunta   G salva')), tabella(salva)]
    # ---- 3. raccordo voce -> file bat/script
    tutte = [('rapida %s' % v[0], v) for v in rapide]   # (percorso, voce)
    for k in [x[0] for x in principale if x[0] in sotto]:
        for v in sotto[k]:
            if v[0] != '0': tutte.append(('%s %s' % (k, v[0]), v))
    for v in salva: tutte.append(('S 1 › %s' % v[0], v))
    for v in cartella: tutte.append(('L › cartella %s' % v[0], v))
    h.append('<h2>Raccordo voce → file bat / script</h2><p class="mut">Per ogni voce i file richiamati (direttamente o tramite le funzioni <code>Az-*</code> e <code>Menu-*</code> dello script), i programmi, se prevede la conferma <b>SI</b> e dove scrive il log. Ogni voce scrive anche una riga in <code>LOG\\NAVIGATORE_&lt;LUOGO&gt;_LOG.MD</code>.</p>')
    h.append('<table><thead><tr><th>Voce</th><th>Cosa fa</th><th>File bat / script</th><th>Programmi</th><th>Conferma SI%s</th><th>Log</th>' % ('' if conferma_si else ' (disattivata)') + '</tr></thead><tbody>')
    per_file = {}
    for perc, (k, t, c, an) in tutte:
        h.append('<tr><td><code>%s</code></td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
            html.escape(perc), html.escape(t),
            ', '.join('<code>%s</code>' % html.escape(x) for x in an['file']) or '<span class="mut">nessuno (codice del navigatore)</span>',
            html.escape(', '.join(an['prog'])) or '-', ('sì' if conferma_si else 'prevista, disattivata') if an['si'] else '-',
            ', '.join('<code>%s</code>' % html.escape(x) for x in an['log']) or '-'))
        for x in an['file']: per_file.setdefault(x, []).append(perc)
    h.append('</tbody></table>')
    # ---- 4. raccordo inverso: file -> voci, e file della cartella BAT non richiamati
    h.append('<h2>Raccordo file → voci</h2><table><thead><tr><th>File</th><th>Voci che lo usano</th></tr></thead><tbody>')
    for x in sorted(per_file): h.append('<tr><td><code>%s</code></td><td>%s</td></tr>' % (html.escape(x), html.escape(' · '.join(per_file[x]))))
    h.append('</tbody></table>')
    presenti = sorted(p.name for p in (RADICE / 'BAT').iterdir() if p.is_file() and p.suffix.lower() in ('.ps1', '.bat'))
    usati = {x.split('\\')[-1] for x in per_file} | {'NAVIGATORE.ps1'}
    liberi = [n for n in presenti if n not in usati]
    h.append('<p class="mut">Ingresso unico: <code>NAVIGATORE_RUST.bat</code> (cartella madre) avvia <code>BAT\\NAVIGATORE.ps1</code>. File di <code>BAT</code> che il navigatore <b>non richiama</b> (servizi indiretti, bat originali o ancora da collegare): %s.</p>' % (
        ', '.join('<code>%s</code>' % html.escape(n) for n in liberi) or 'nessuno'))
    h.append('<p class="mut">Gli stessi tasti hanno significati diversi nei diversi menu (per esempio <code>M</code>, <code>S</code>, <code>D</code>, <code>R</code>): vale la tabella del menu in cui ci si trova.</p>')
    # ---- 5. aiuto delle voci (regola 8 del navigatore): nell'ordine dei menu, con il controllo di presenza e lunghezza
    elenco_aiuti = [('menu %s' % k, t, aiuti.get(('menu', k))) for k, t, _ in principale]
    elenco_aiuti += [('rapida %s' % v[0], v[1], aiuti.get(('rapida', v[0]))) for v in rapide]
    for k in [x[0] for x in principale if x[0] in sotto]:
        elenco_aiuti += [('%s %s' % (k, v[0]), v[1], aiuti.get((k, v[0]))) for v in sotto[k] if v[0] != '0']
    elenco_aiuti += [('L > cartella %s' % v[0], v[1], aiuti.get(('cartella', v[0]))) for v in cartella]
    for perc, t, a_ in elenco_aiuti:
        if a_ is None: avviso('NAVIGATORE: voce %s senza aiuto (punto 8 della regola 1.1 di 97_REGOLE\\REGOLE.md)' % perc)
        elif len(a_[1]) > MAX_RIGHE_AIUTO: avviso('NAVIGATORE: aiuto della voce %s di %d righe, oltre il massimo di %d' % (perc, len(a_[1]), MAX_RIGHE_AIUTO))
        elif not a_[1]: avviso('NAVIGATORE: aiuto della voce %s vuoto' % perc)
    scrivi_voci_md(principale, tutte, liberi, conferma_si, elenco_aiuti)
    return '\n'.join(h)

def scrivi_voci_md(principale, tutte, liberi, conferma_si, elenco_aiuti):
    """Elenco delle voci del navigatore in markdown (97_REGOLE/NAVIGATORE_VOCI.md), dagli stessi dati della pagina HTML:
    serve a chi lavora sul progetto (anche Claude) per sapere cosa c'è senza leggere NAVIGATORE.ps1. Si scrive solo se cambia."""
    def c(t): return str(t).replace('|', '\\|').replace('\n', ' ')
    def codici(xs): return ', '.join('`%s`' % x for x in xs) or '-'
    r = ['# NAVIGATORE - voci in uso (GENERATO)', '',
         '> **File generato** da `01_MAPPE\\genera_mappe.py` leggendo `BAT\\NAVIGATORE.ps1`: **non si modifica a mano**. '
         'Si rigenera con la mappa (menu `P`, voce 2). Le regole del navigatore sono in `97_REGOLE\\REGOLE.md`, capitolo 1 NAVIGATORE.', '',
         'Ingresso unico: `NAVIGATORE_RUST.bat` nella cartella madre. Conferma `SI`: %s.' % ('attiva' if conferma_si else 'disattivata (`$ConfermaSI = $false`)'), '',
         '## Menu principale', '', '| Lettera | Menu |', '|---|---|']
    r += ['| `%s` | %s |' % (c(k), c(t)) for k, t, _ in principale]
    r += ['', '## Tutte le voci', '', 'La colonna **Voce** dice dove si trova: `R 1` = menu `R`, voce 1; `rapida M` = azione a una lettera del menu principale; `L > cartella` = dentro una cartella del menu `L`. Ogni voce lascia un log in `LOG\\NAVIGATORE` (regola 2.4.7); la colonna **Log** indica quello di dettaglio.', '',
          '| Voce | Cosa fa | Quando compare | File | Programmi | SI | Log |', '|---|---|---|---|---|---|---|']
    for perc, (k, t, cond, an) in tutte:
        r.append('| `%s` | %s | %s | %s | %s | %s | %s |' % (c(perc.replace('›', '>')), c(t), c(cond) or 'sempre', codici(an['file']),
                 c(', '.join(an['prog'])) or '-', 'sì' if an['si'] else '-', codici(an['log'])))
    r += ['', 'File di `BAT` che il navigatore non richiama: %s.' % (codici(liberi) if liberi else 'nessuno'), '']
    # aiuto delle voci, come si legge nel navigatore con ? AIUTO DI QUESTO MENU (scritto in BAT\NAVIGATORE.ps1 con Con-Aiuto)
    senza = [p for p, _, a_ in elenco_aiuti if a_ is None]
    lunghi = [p for p, _, a_ in elenco_aiuti if a_ is not None and len(a_[1]) > MAX_RIGHE_AIUTO]
    r += ['## Aiuto delle voci', '',
          'Lo stesso testo che il navigatore mostra con `?` AIUTO DI QUESTO MENU (punto 8 della regola 1.1 di `97_REGOLE\\REGOLE.md`): massimo %d righe, poi il rimando alla regola. ' % MAX_RIGHE_AIUTO +
          'Voci senza aiuto: %s. Aiuti oltre %d righe: %s.' % (codici(senza) if senza else 'nessuna', MAX_RIGHE_AIUTO, codici(lunghi) if lunghi else 'nessuno'), '']
    for perc, t, a_ in elenco_aiuti:
        r += ['### `%s` %s' % (perc, c(t)), '']
        if a_ is None:
            r += ['**Aiuto mancante.**', '']
            continue
        r += ['```'] + a_[1] + ['```', '', 'Spiegazione completa: %s' % a_[0], '']
    testo = '\r\n'.join(r)
    f = RADICE / '97_REGOLE' / 'NAVIGATORE_VOCI.md'
    if not f.exists() or f.read_bytes().decode('utf-8') != testo:   # read_bytes: confronta anche i fine riga
        f.write_text(testo, encoding='utf-8', newline='')
        print('Scritto %s' % f)

def sezione_md(nome, inizio):
    """(titolo, corpo) della sezione '## <inizio>...' di un .md, fino alla sezione '## ' seguente o alla fine; None se manca.
    Serve a mostrare nella mappa un testo che resta scritto in un solo posto (principio 4)."""
    f = RADICE / nome
    t = leggi(f).replace('\r\n', '\n') if f.exists() else ''
    m = re.search(r'^(#{2,3}) ((?:[\d.]+ )?%s[^\n]*)\n' % re.escape(inizio), t, re.M)
    if not m:
        avviso('%s: sezione "%s" non trovata' % (nome, inizio))
        return None
    fine = re.compile(r'^#{2,%d} ' % len(m.group(1)), re.M).search(t, m.end())
    return m.group(2), t[m.end():fine.start() if fine else len(t)]

servizi = []   # (id, titolo, descrizione, pagina html)
def servizio_da_file(sid, titolo, desc, nome):
    f = RADICE / nome
    servizi.append((sid, titolo, desc, md(leggi(f)) if f.exists() else '<p class="mut">%s non trovato.</p>' % html.escape(nome)))
    if not f.exists(): avviso('%s non trovato' % nome)

def servizio_da_sezione(sid, titolo, desc, nome, inizio):
    s = sezione_md(nome, inizio)
    nota = '<p class="mut">Dalla sezione <b>%s</b> di <code>%s</code>: si modifica solo lì.</p>' % (html.escape(inizio), html.escape(nome.replace('/', '\\')))
    servizi.append((sid, titolo, desc, (md(s[1]) + nota) if s else '<p class="mut">Sezione non trovata.</p>'))
# NOTA: il README personale (README_APPUNTI_PERSONALI.md) NON entra mai nella mappa.
servizio_da_file('_s_todo', 'TODO', 'attività e idee da finire', 'TODO.md')
servizio_da_file('_s_done', 'DONE', 'cosa è stato fatto', 'DONE.md')
servizio_da_sezione('_s_schema', 'SCHEMA DI LAVORO', 'CLAUDE, REGOLE, TODO e DONE: a che cosa serve ciascuno e perché (regola 4.8)', '97_REGOLE/REGOLE.md', 'Schema di lavoro')
servizio_da_sezione('_s_progetti', 'MAPPA DEI PROGETTI', 'tutti i progetti con codice, cartella e pagina (regola 4.7)', '97_REGOLE/REGOLE.md', 'Mappa dei progetti')
servizi.append(('_s_claude', 'CLAUDE', 'regole di programmazione e tabella dei menu', pagina_claude()))
servizi.append(('_s_navigatore', 'NAVIGATORE', 'specifiche dei menu del navigatore (tasti, azioni, condizioni)', pagina_navigatore()))
servizi.append(('_s_git', 'GIT E REPOSITORY', 'repository RUST_..., commit e push collettivi o parziali, file hash, salvataggi', pagina_git()))
servizio_da_file('_s_readme', 'README_RUST_PROJECT', 'il README generale', 'README_RUST_PROJECT.MD')
servizio_da_file('_s_piano', 'PIANO', 'piano di progetto e decisioni', 'PIANO_PROGETTO_RUST.md')
servizi.append(('_s_itodo', 'INDICE TODO', 'attività di tutti i livelli', indice_todo()))
servizi.append(('_s_idone', 'INDICE DONE', 'ultime cose fatte', indice_done()))
# che cosa contiene ogni database SQLite: l'unica cosa scritta a mano della mappa dei database (un file nuovo senza descrizione è un avviso)
DESCRIZIONI_SQLITE = {
    '04_CASA': 'Casa: rate TARI del micro Rust 04_TARI',
    '05_COND_ESPORTAZIONI': 'Condominio: fotografie dei dati Access per il recupero (regola 6.3.7)',
    '05_COND': 'Condominio: soggetti, unità, titolarità, millesimi, preventivo, riparto, mastro',
    '08_LOTT': 'Lotto per il programma Rust: estrazioni, schedine, definizioni; delle combinazioni solo quelle con scelte o note',
    '50_SQLI': 'Griglia dei TODO (/my_griglia): copia generata, si rifà a ogni apertura',
    'CASSAFORTE_10_PASS': 'Password: ogni voce tutta cifrata',
}
GH_AVVISO, GH_LIMITE = 50, 100   # MB per file: da 50 GitHub avvisa, oltre 100 rifiuta (regola 6.3.4)
def mappa_database():
    """Mappa dei database di 50_SQLI\\DATI: contenuto, peso di adesso, se vanno su GitHub (lo dice git) e quanto manca al limite."""
    import sqlite3, subprocess
    liv = RADICE / '50_SQLI'; dati = liv / 'DATI'
    def su_git(p):   # False = escluso dal .gitignore
        try:
            return subprocess.run(['git', '-C', str(liv), 'check-ignore', '-q', str(p)], capture_output=True, timeout=20).returncode != 0
        except (OSError, subprocess.SubprocessError):
            return True
    def semaforo(mb, git):
        if mb >= GH_LIMITE: testo, colore = 'OLTRE IL LIMITE', '#c62828'
        elif mb >= GH_AVVISO: testo, colore = 'ATTENZIONE', '#e07b00'
        else: testo, colore = 'OK', '#2e7d32'
        if not git: testo, colore = 'escluso', '#667'
        return '<b style="color:%s">%s</b><br><span class="mut">%.1f%% del limite</span>' % (colore, testo, mb * 100 / GH_LIMITE)
    def num(x, dec=0): return ('{:,.%df}' % dec).format(x).replace(',', '_').replace('.', ',').replace('_', '.')
    righe = []
    presenti = {p.stem: p for p in sorted(dati.glob('*.sqlite'))}
    for nome in sorted(set(DESCRIZIONI_SQLITE) | set(presenti)):
        p = presenti.get(nome); file = 'DATI\\%s.sqlite' % nome
        if nome not in DESCRIZIONI_SQLITE: avviso('50_SQLI: %s.sqlite senza descrizione (DESCRIZIONI_SQLITE in genera_mappe.py)' % nome)
        desc = html.escape(DESCRIZIONI_SQLITE.get(nome, 'da descrivere'))
        git = su_git(dati / (nome + '.sqlite')); si = '<b>SÌ</b>' if git else '<b>NO</b>, resta solo sul PC'
        if p is None:
            righe.append((file, desc, '-', '-', si, 'non presente su questo PC')); continue
        mb = p.stat().st_size / 1048576; micro = {}
        try:
            c = sqlite3.connect(p.as_uri() + '?mode=ro', uri=True)
            for (t,) in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall():
                m = micro.setdefault(t.split('_TB')[0], [0, 0]); m[0] += 1
                m[1] += c.execute('SELECT count(*) FROM "%s"' % t.replace('"', '""')).fetchone()[0]
            c.close(); tab = '<br>'.join('%s: %d tab., %s righe' % (html.escape(k), v[0], num(v[1])) for k, v in sorted(micro.items()))
        except sqlite3.Error as e:
            tab = 'non leggibile'; avviso('50_SQLI: %s non leggibile: %s' % (p.name, e))
        if git and mb >= GH_AVVISO: avviso('50_SQLI: %s pesa %.0f MB (limite di GitHub: %d MB per file)' % (p.name, mb, GH_LIMITE))
        righe.append((file, desc, tab, num(mb, 2), si, semaforo(mb, git)))
    for d in sorted(x for x in dati.iterdir() if x.is_dir()) if dati.is_dir() else []:   # dati in CSV: il limite vale per il singolo file
        tutti = [x for x in d.rglob('*') if x.is_file()]
        if not tutti: continue
        g = max(tutti, key=lambda x: x.stat().st_size); mb = g.stat().st_size / 1048576; git = su_git(g)
        if git and mb >= GH_AVVISO: avviso('50_SQLI: %s pesa %.0f MB (limite di GitHub: %d MB per file)' % (g.name, mb, GH_LIMITE))
        righe.append(('DATI\\%s' % d.name, 'Tutti i dati in CSV, con i proprietari Access vuoti e i gestori (regola 5.2.12)', '%d tabelle in CSV<br>file più grande: %s, %s MB' % (
            sum(x.name.startswith('P') and x.suffix == '.csv' for x in tutti), html.escape(g.name), num(mb, 2)),
            num(sum(x.stat().st_size for x in tutti) / 1048576, 2), '<b>SÌ</b>' if git else '<b>NO</b>', semaforo(mb, git)))
    return ('<h2 id="mappa-database">MAPPA DEI DATABASE SQLITE</h2><p>Limite di GitHub: <b>%d MB per file</b>; da %d MB la mappa segnala ATTENZIONE. '
            'Tutto va nella repository <b>privata</b> <code>RUST_50_SQLI</code>. Pesi, righe e stato si rileggono a ogni rigenerazione della mappa.</p>'
            '<table><thead><tr><th>NRO</th><th>Database</th><th>Che cosa contiene</th><th>Micro e tabelle</th><th>Peso (MB)</th><th>GitHub</th><th>Limite</th></tr></thead><tbody>' % (GH_LIMITE, GH_AVVISO)
            + ''.join('<tr><td>%d</td><td><code>%s</code></td><td>%s</td><td>%s</td><td style="text-align:right">%s</td><td>%s</td><td>%s</td></tr>' % ((n, html.escape(r[0])) + r[1:]) for n, r in enumerate(righe, 1))
            + '</tbody></table>')
servizio_da_sezione('_s_sqlite', 'SQLITE', 'database SQLite dei micro Rust (livello 50): contenuto, peso, quali vanno su GitHub', '97_REGOLE/REGOLE.md', '6 SQLITE')
servizi[-1] = servizi[-1][:3] + (mappa_database() + servizi[-1][3],)
servizio_da_sezione('_s_servizi_utili', 'SERVIZI UTILI da mantenere', 'servizi di Windows da non chiudere mai: a cosa servono (regola 2.5.6)', 'TODO.md', 'SERVIZI UTILI da mantenere')
servizio_da_file('_s_crate_di_base', 'CRATE DI BASE', 'i crate da cui si costruiscono gli oggetti di tutti i progetti Rust: cosa fanno, come funzionano, come si usano', '94_CRAT/PROGETTO_CRAT.md')
servizio_da_file('_s_egui', 'EGUI_CUSTOM', 'libreria di componenti grafici egui: elenco dei .md dei componenti con breve descrizione', '96_LIB/EGUI_CUSTOM.md')
servizio_da_sezione('_s_clippy', 'CLIPPY', 'a cosa serve clippy, il controllore del codice Rust usato nel collaudo', '97_REGOLE/REGOLE.md', 'Clippy')

# ---- REGOLE: tabella numerata di 97_REGOLE\REGOLE.md (doppio clic = dettaglio). Tutto letto dai .md: nessun testo copiato.
def sezioni_md(testo):
    """[(titolo, corpo)] delle sezioni '## ' di un .md."""
    return [(m.group(1).strip(), m.group(2)) for m in re.finditer(r'(?ms)^## ([^\n]*)\n(.*?)(?=^## |\Z)', testo.replace('\r\n', '\n'))]

def sintesi(corpo, massimo=220):
    """Prima frase utile di una sezione, senza segni markdown (le tabelle e i blocchi di codice si saltano)."""
    nel_codice = False
    for r in corpo.split('\n'):
        r = r.strip()
        if r.startswith('```'): nel_codice = not nel_codice; continue
        if nel_codice or not r or r.startswith('|') or r.startswith('#'): continue
        r = re.sub(r'^([-*]|\d+\.)\s+', '', r).lstrip('> ')
        r = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', r).replace('**', '').replace('`', '')
        m = re.match(r'(.{30,}?[.;])(\s|$)', r)
        s = m.group(1) if m else r
        return s if len(s) <= massimo else s[:massimo - 1].rsplit(' ', 1)[0] + '…'
    return 'tabella o elenco: vedi il dettaglio'

def fonti_regole():
    """[(nome, file, link della pagina)]: CLAUDE.md della radice e 97_REGOLE\\REGOLE.md, il solo file delle regole (dal 2026-12-18)."""
    return [('CLAUDE', RADICE / 'CLAUDE.md', '#_s_claude'), ('REGOLE', REGOLE_MD, '#97_REGOLE@REGOLE')]

REGOLE_MD = RADICE / '97_REGOLE' / 'REGOLE.md'

def regole_numerate():
    """[(numero, titolo, sintesi, capitolo?)] dalla 'Tabella delle regole' di REGOLE.md (decisione dell'utente, 2026-12-18:
    regole in una tabella con indice numerico). Controlla che ogni riga abbia il suo titolo numerato ('## <n> ...' per i
    capitoli, '### <n.m> ...' per le regole) e viceversa: ogni differenza e' un avviso."""
    if not REGOLE_MD.exists():
        avviso('97_REGOLE\\REGOLE.md non trovato'); return []
    t = leggi(REGOLE_MD).replace('\r\n', '\n')
    tab = sezione(t, 'Tabella delle regole')
    righe = []
    for r in tab.split('\n'):
        c = [x.strip() for x in r.strip().strip('|').split('|')] if r.strip().startswith('|') else []
        if len(c) < 3 or c[0] in ('N.', '') or c[0].startswith('---'): continue
        num = c[0].strip('*')
        righe.append((num, c[1].strip('*'), c[2], '.' not in num))
    titoli = {}
    for m in re.finditer(r'^(##|###) (\d+(?:\.\d+)?) (.*)$', t, re.M):
        titoli[m.group(2)] = m.group(2) + ' ' + m.group(3)
    nella_tabella = [r[0] for r in righe]
    for n in nella_tabella:
        if n not in titoli: avviso('REGOLE.md: la regola %s della tabella non ha il titolo numerato' % n)
    for n in titoli:
        if n not in nella_tabella: avviso('REGOLE.md: il titolo %s non ha la sua riga nella tabella delle regole' % n)
    if len(set(nella_tabella)) != len(nella_tabella): avviso('REGOLE.md: numeri ripetuti nella tabella delle regole')
    return [(n, tit, sint, cap, titoli.get(n, n + ' ' + tit)) for n, tit, sint, cap in righe]

def righe_indice_argomenti():
    """[(argomento, se devi, regola, codice)] dalla tabella 'Indice per argomento' di CLAUDE.md (scritta solo lì)."""
    s = sezione_md('CLAUDE.md', 'Indice per argomento')
    out = []
    for r in (s[1].split('\n') if s else []):
        if not r.strip().startswith('|'): continue
        c = [x.strip() for x in r.strip().strip('|').split('|')]
        if len(c) < 4 or c[0].startswith('---') or c[0] == 'Argomento': continue
        out.append(tuple(c[:4]))
    return out

def pagina_indice_argomenti():
    """Pagina INDICE PER ARGOMENTO: la tabella di CLAUDE.md con, per ogni argomento, i collegamenti alle sezioni di DONE e TODO
    della radice (stesso nome), il numero di voci e la data dell'ultima voce fatta. Nessun testo copiato: si legge tutto dai .md."""
    s = sezione_md('CLAUDE.md', 'Indice per argomento')
    if not s: return '<p class="mut">Sezione "Indice per argomento" di CLAUDE.md non trovata.</p>'
    done = leggi(RADICE / 'DONE.md').replace('\r\n', '\n') if (RADICE / 'DONE.md').exists() else ''
    todo = leggi(RADICE / 'TODO.md').replace('\r\n', '\n') if (RADICE / 'TODO.md').exists() else ''
    def blocco(testo, livello, titolo):
        # corpo della sezione '<livello> titolo' fino alla sezione seguente dello stesso livello o di uno superiore
        m = re.search(r'(?ms)^%s %s[ \t]*\n(.*?)(?=^#{1,%d} |\Z)' % (livello, re.escape(titolo), len(livello)), testo)
        return m.group(1) if m else None
    testo_intro = '\n'.join(r for r in s[1].split('\n') if not r.strip().startswith('|'))
    h = [md(testo_intro),
         '<table><thead><tr><th>Argomento</th><th>Se devi...</th><th>Regola</th><th>Codice principale</th><th>DONE</th><th>TODO</th></tr></thead><tbody>']
    for arg, se_devi, regola, cod in righe_indice_argomenti():
        b = blocco(done, '##', arg)
        if b is None:
            avviso('DONE.md: manca la sezione "## %s" (argomento di CLAUDE.md)' % arg); cd = '<span class="mut">manca</span>'
        else:
            date = re.findall(r'^### .*\((\d{4}-\d{2}-\d{2})\)', b, re.M)
            cd = '<a href="#_s_done~%s">%d voci</a>%s' % (slug(arg), len(re.findall(r'^### ', b, re.M)), (' <span class="mut">ultima ' + max(date) + '</span>') if date else '')
        t = blocco(todo, '###', arg)
        att = len(re.findall(r'^- \*\*\[%s\]' % re.escape(arg), todo, re.M))
        if t is None:
            avviso('TODO.md: manca la sezione "### %s" (argomento di CLAUDE.md)' % arg); ct = '<span class="mut">manca</span>'
        else:
            ct = '<a href="#_s_todo~%s">%d da fare</a>%s' % (slug(arg), len(re.findall(r'^\d+\.\s', t, re.M)), (' <span class="mut">+ %d attiva</span>' % att) if att else '')
        h.append('<tr><td><b>%s</b></td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>' % (
            html.escape(arg), inline(se_devi), inline(regola), inline(cod), cd, ct))
    h.append('</tbody></table><p class="mut">Dalla sezione <b>Indice per argomento</b> di <code>CLAUDE.md</code>: si modifica solo lì; '
             'le colonne DONE e TODO contano le voci delle sezioni con lo stesso nome in <code>DONE.md</code> e <code>TODO.md</code> della radice.</p>')
    return '\n'.join(h)

def cartelle_libere():
    """[(cartella, scopo)] dalla tabella 'Cartelle libere' di CLAUDE.md (righe con il nome tra apici inversi)."""
    f = RADICE / 'CLAUDE.md'
    m = re.search(r'(?ms)^\*\*Cartelle libere\*\*.*?\n((?:\|.*\n?)+)', leggi(f).replace('\r\n', '\n')) if f.exists() else None
    if not m:
        avviso('CLAUDE.md: tabella "Cartelle libere" non trovata (panoramica senza cartelle libere)')
        return []
    return [(c.group(1), c.group(2).strip()) for c in re.finditer(r'^\|\s*`([^`]+)`\s*\|(.*?)\|\s*$', m.group(1), re.M)]

def panoramica_progetto():
    """Tutte le cartelle del progetto: livelli e micro (tabella_menu, dal disco e dal catalogo) e cartelle libere (da CLAUDE.md)."""
    h = ['<h2 id="h-panoramica-del-progetto">Panoramica del progetto</h2>',
         '<p>Tutte le cartelle di <b>RUST_PROJECT</b>. Clic sul nome = pagina della cartella; clic su una scheda = documento. '
         'Livelli e micro si leggono dal disco e dal catalogo <code>03_CODICI\\CODICI.csv</code>, le cartelle libere dalla tabella di <a href="#_s_claude~crate-di-servizio-livelli-96-99">CLAUDE.md</a>.</p>',
         '<table><thead><tr><th>Cartella</th><th>Descrizione</th><th>Crate</th><th>Stato</th><th>Schede</th></tr></thead><tbody>', tabella_menu(top_ids)]
    for nome, scopo in cartelle_libere():
        h.append('<tr><td style="padding-left:10px"><code>%s</code> <span class="mut">(cartella libera)</span></td><td colspan="4">%s</td></tr>' % (html.escape(nome), inline(scopo)))
    return ''.join(h) + '</tbody></table>'

def pagina_regole_breve():
    """Pagina REGOLE: panoramica del progetto e tabella numerata delle regole di 97_REGOLE\\REGOLE.md. Casella di ricerca
    (numero o parola); doppio clic su una riga = dettaglio della regola nella scheda REGOLE di 97_REGOLE (richiesta
    dell'utente, 2026-12-18). Nessun testo copiato: tutto letto da REGOLE.md."""
    cerca = ("var q=this.value.toLowerCase();document.querySelectorAll('#tab-regole tr.rg').forEach("
             "function(r){r.style.display=r.textContent.toLowerCase().indexOf(q)<0?'none':''})")
    h = ['<p>In alto la <b>panoramica del progetto</b> (tutte le cartelle), sotto la <b>tabella delle regole</b> di '
         '<code>97_REGOLE\\REGOLE.md</code>, una per riga con il suo <b>numero unico</b>. <b>Doppio clic su una regola</b> = si apre il dettaglio, '
         'gi&agrave; al punto giusto. Le regole d\'oro e quelle dei microprogetti sono in <a href="#_s_claude~regole-d-oro">CLAUDE.md</a>. '
         'Pagina <b>generata</b>: si aggiorna da sola.</p>',
         panoramica_progetto(),
         '<h2 id="h-regole">Regole</h2>',
         '<p><input type="search" placeholder="cerca: numero (2.1) o parola" oninput="%s" style="width:320px;padding:4px"></p>' % html.escape(cerca),
         '<table id="tab-regole"><thead><tr><th style="width:60px">N.</th><th style="width:30%">Regola (doppio clic = dettaglio)</th><th>Sintesi</th></tr></thead><tbody>']
    for num, tit, sint, cap, titolo in regole_numerate():
        dest = '#97_REGOLE@REGOLE~' + slug(titolo)
        stile = 'cursor:pointer' + (';background:var(--bg);font-weight:bold' if cap else '')
        h.append('<tr class="rg" style="%s" title="doppio clic: dettaglio della regola %s" ondblclick="location.hash=\'%s\'"><td>%s</td><td>%s</td><td>%s</td></tr>' % (
            stile, html.escape(num), dest, html.escape(num), inline(tit), inline(sint)))
    return '\n'.join(h + ['</tbody></table>'])

servizi.append(('_s_regole', 'REGOLE', 'panoramica del progetto e tabella numerata delle regole (97_REGOLE\\REGOLE.md): doppio clic = dettaglio', pagina_regole_breve()))

# ---- DOCUMENTAZIONE CODICE RUST: la spiegazione del codice, letta dai commenti //! e /// dei file .rs (97_REGOLE\REGOLE.md, regola 3.4 Commenti)
CARTELLE_ESCLUSE_RS = {'98_TARGET', 'SALVATAGGI', 'LOG', 'ACCESS', 'BAT', '.git', 'target', '94_CRAT'}   # 94_CRAT: copia di una libreria esterna, non codice nostro
TIPI_RS = [(r'^(pub(\([^)]*\))? )?(const )?(async )?(unsafe )?fn ', 'funzione'), (r'^(pub(\([^)]*\))? )?struct ', 'struttura'),
           (r'^(pub(\([^)]*\))? )?enum ', 'enumerazione'), (r'^(pub(\([^)]*\))? )?(const|static) ', 'costante'),
           (r'^(pub(\([^)]*\))? )?trait ', 'trait'), (r'^(pub(\([^)]*\))? )?type ', 'tipo'), (r'^(pub(\([^)]*\))? )?mod ', 'modulo'),
           (r'^(pub(\([^)]*\))? )?macro_rules!', 'macro'), (r'^(pub(\([^)]*\))? )?[a-z_][a-z0-9_]*\s*:', 'campo'),
           (r'^[A-Z][A-Za-z0-9_]*\s*(\(|\{|,|=|$)', 'variante')]

def file_rust():
    """[(crate, file .rs relativo alla radice)] di tutti i crate del progetto: cartelle con Cargo.toml e src."""
    out = []
    for cargo in sorted(RADICE.rglob('Cargo.toml')):
        rel = cargo.relative_to(RADICE)
        if any(parte in CARTELLE_ESCLUSE_RS or parte.startswith('AA_') for parte in rel.parts[:-1]):
            continue
        m = re.search(r'(?ms)^\[package\].*?^name\s*=\s*"([^"]+)"', leggi(cargo))
        if not m or not (cargo.parent / 'src').is_dir():
            continue
        for f in sorted((cargo.parent / 'src').rglob('*.rs')):
            out.append((m.group(1), f))
    return out

def analizza_rs(testo):
    """(commento del modulo, [(contenitore, firma, tipo, spiegazione)]) di un file .rs.
    Il modulo e' il blocco //! iniziale; ogni elemento e' un blocco /// seguito (dopo gli attributi #[...]) dalla riga
    che dichiara l'elemento. I test (#[cfg(test)]) non entrano: sono una prova, non una spiegazione."""
    righe = testo.replace('\r\n', '\n').split('\n')
    modulo, elementi, doc, contenitore = [], [], [], ''
    for n, r in enumerate(righe):
        s = r.strip()
        if s.startswith('#[cfg(test)]'):
            break
        if s.startswith('//!'):
            modulo.append(s[3:][1:] if s[3:].startswith(' ') else s[3:]); continue
        if s.startswith('///'):
            doc.append(s[3:][1:] if s[3:].startswith(' ') else s[3:]); continue
        if not s or s.startswith('#[') or s.startswith('#!['):
            continue   # le righe vuote e gli attributi non cambiano ne' il contenitore ne' il commento in attesa
        rientro = len(r) - len(r.lstrip())
        # contenitore corrente: struct, enum, impl o trait al primo livello (serve a scrivere StatoAlbero > apri_tutto)
        if rientro == 0:
            mc = re.match(r'^(pub(\([^)]*\))? )?(struct|enum|trait|impl(<[^>]*>)?)\s+(?:[\w:<>, ]+\s+for\s+)?([A-Za-z_][\w]*)', s)
            contenitore = mc.group(5) if mc and s.rstrip().endswith('{') else ''
        if doc:
            # firma su piu' righe (parametri a capo): si uniscono le righe fino alla graffa o al punto e virgola
            firma, k = s, n
            while firma.endswith(('(', ',')) and k + 1 < len(righe) and not re.search(r'[{;]\s*$', firma):
                k += 1
                firma += ' ' + righe[k].strip()
            firma = re.sub(r'\(\s+', '(', re.sub(r',\s*\)', ')', firma))
            firma = re.sub(r'\s*(\{.*)?$', '', firma).rstrip(',;').strip()
            tipo = next((nome for pat, nome in TIPI_RS if re.match(pat, s)), 'elemento')
            elementi.append((contenitore if rientro > 0 else '', firma, tipo, '\n'.join(doc)))
        doc = []
    return '\n'.join(modulo), elementi

def pagina_libreria_codice():
    file = file_rust()
    analisi = [(c, f, *analizza_rs(leggi(f))) for c, f in file]
    totale = sum(len(a[3]) for a in analisi)
    h = ['<p>La <b>spiegazione di tutto il codice Rust</b> del progetto: per ogni crate e ogni file, a cosa serve il modulo e cosa fa '
         'ogni elemento (funzioni, strutture e campi, costanti). <b>Pagina generata</b> dai commenti <code>//!</code> e <code>///</code> '
         'dei file <code>.rs</code>: si aggiorna da sola; per cambiare una spiegazione si corregge il commento nel codice '
         '(<a href="#97_REGOLE@RUST~commenti-la-spiegazione-del-codice">regola dei commenti</a>). '
         'In tutto <b>%d file</b> e <b>%d elementi</b>.</p>' % (len(analisi), totale),
         '<h2 id="h-indice-dei-file">Indice dei file</h2>',
         '<table><thead><tr><th>Crate</th><th>File (clic = spiegazione)</th><th>A cosa serve</th><th>Elementi</th></tr></thead><tbody>']
    for c, f, modulo, elementi in analisi:
        rel = str(f.relative_to(RADICE))
        h.append('<tr><td><code>%s</code></td><td><a href="#_s_codice~%s">%s</a></td><td>%s</td><td>%d</td></tr>' % (
            html.escape(c), slug(c + ' ' + rel), html.escape(f.name), html.escape(sintesi(modulo) if modulo.strip() else 'manca il commento //! del modulo'), len(elementi)))
    h.append('</tbody></table>')
    for c, f, modulo, elementi in analisi:
        rel = str(f.relative_to(RADICE))
        h.append('<h2 id="h-%s">%s &rsaquo; %s</h2><p class="mut"><code>%s</code> &middot; <a href="#_s_codice~indice-dei-file">torna all\'indice</a></p>' % (
            slug(c + ' ' + rel), html.escape(c), html.escape(f.name), html.escape(rel)))
        h.append(md(modulo) if modulo.strip() else '<p class="mut">Manca il commento <code>//!</code> del modulo.</p>')
        if elementi:
            h.append('<table><thead><tr><th style="width:38%">Elemento</th><th>Tipo</th><th>Spiegazione</th></tr></thead><tbody>')
            for cont, firma, tipo, doc in elementi:
                h.append('<tr><td>%s<code>%s</code></td><td>%s</td><td>%s</td></tr>' % (
                    ('<span class="mut">%s &rsaquo;</span> ' % html.escape(cont)) if cont else '', html.escape(firma), tipo, md(doc)))
            h.append('</tbody></table>')
    return '\n'.join(h)

# --- elenco delle MAPPE (.html) e dei PROGRAMMI (Rust .exe) in ELENCO_MAPPE_E_PROGRAMMI.md (richiesta dell'utente, 2026-12-19)
def scrivi_elenchi_md():
    """Elenco dettagliato dei nomi dei file .html (MAPPE) e .exe (PROGRAMMI), ognuno con la sua attività in breve,
    da aprire a ogni nuova sessione con le chiavi "apri elenco .html" e "apri elenco rust.exe".
    Ci si riferisce a mappe e programmi SOLO con questi nomi (97_REGOLE\\REGOLE.md, regola 4.6).
    Attività: per le mappe dalla descrizione del livello, per i programmi dalla `description` del Cargo.toml."""
    import subprocess, json
    r = ['# ELENCO DEI FILE .html (MAPPE) E .exe (PROGRAMMI)', '',
         'File generato da `01_MAPPE\\genera_mappe.py` a ogni rigenerazione delle mappe: non si modifica a mano.',
         'Ci si riferisce a mappe e programmi **solo con questi nomi**. Un nome nuovo si sceglie con la regola 4.6 di `97_REGOLE\\REGOLE.md` (`MAPPA_<NN_COD>.html`, `programma_<nn>_<cod>.exe`).', '',
         '## ELENCO DEI FILE .html (MAPPE)', '', 'Chiave di ricerca: **`apri elenco .html`**; in Sublime: `$Elenco$Html`.', '',
         'Pagine HTML generate: si aprono nel browser e si leggono, non lavorano sui dati.', '',
         '| Nome del file | Attività (in breve) | Dove sta | Come si apre |', '|---|---|---|---|']
    mappe = [('MAPPA_GENERALE.html', 'consultare tutto il progetto: livelli e micro con README, TODO e DONE; SERVIZI (regole, indice per argomento, git, documentazione del codice)', '01_MAPPE', 'navigatore `M`')]
    for tid in top_ids:
        if tid == '01_MAPPE': continue
        d = (byid[tid]['d'] or '').strip().rstrip('.') or tid
        mappe.append(('MAPPA_%s.html' % tid, 'consultare il livello %s, %s: i suoi micro con README, TODO e DONE' % (tid, d), tid, 'navigatore `P` 9, poi il livello'))
    for nome, cosa, dove, come in mappe:
        c = '' if (RADICE / dove / nome).exists() else ' *(non ancora generata)*'
        r.append('| **`%s`**%s | %s | `%s\\` | %s |' % (nome, c, cosa.replace('|', '/'), dove, come))
    r += ['', '**Per aprire questa tabella:** `apri elenco .html` · `apri file .html` · `apri elenco file .html`']
    r += ['', '## ELENCO DEI FILE .exe (PROGRAMMI)', '', 'Chiave di ricerca: **`apri elenco rust.exe`**; in Sublime: `$Elenco$Rust_exe`.', '',
          'Eseguibili Rust: si compilano e si avviano, lavorano sui dati. Si trovano in `98_TARGET\\debug\\` (prova, con la finestra dei log) e `98_TARGET\\release\\` (definitivo).', '',
          '| Nome del file | Attività (in breve) | Crate (cartella) | Compilato | Come si avvia |', '|---|---|---|---|---|']
    try:
        meta = json.loads(subprocess.run(['cargo', 'metadata', '--no-deps', '--format-version', '1'], cwd=str(RADICE),
                                         capture_output=True, timeout=120).stdout.decode('utf-8', 'replace'))
    except (OSError, subprocess.SubprocessError, ValueError) as e:
        avviso('PROGRAMMI: cargo metadata non riuscito (%s)' % e); meta = {'packages': []}
    righe = []
    for pk in meta.get('packages', []):
        cart = Path(pk['manifest_path']).parent
        try: rel = str(cart.relative_to(RADICE))
        except ValueError: continue
        for t in pk.get('targets', []):
            if 'bin' not in t.get('kind', []): continue
            if not t['name'].startswith('programma_'):
                avviso('PROGRAMMI: %s non segue la regola 4.6 (programma_<nn>_<cod>)' % t['name'])
            generale = t['name'] == 'programma_generale'
            cosa = (pk.get('description') or '').strip().rstrip('.')
            fatti = [prof for prof in ('debug', 'release') if (RADICE / '98_TARGET' / prof / (t['name'] + '.exe')).exists()]
            avvio = 'navigatore `R` 1 (debug), `R` 2 (release)' if generale else '`cargo run -p %s --bin %s`' % (pk['name'], t['name'])
            righe.append((0 if generale else 1, t['name'], '| **`%s.exe`** | %s | `%s` (`%s\\`) | %s | %s |' % (
                t['name'], cosa.replace('|', '/'), pk['name'], rel, ', '.join(fatti) or 'no', avvio),
                (t['name'] + '.exe', cosa, pk['name'], rel, ', '.join(fatti) or 'no', avvio)))
    r += [x[2] for x in sorted(righe)] + ['', 'I micro senza `.exe` sono librerie: si usano dentro `programma_generale.exe`.', '',
          '**Per aprire questa tabella:** `apri elenco rust.exe` · `apri file rust.exe` · `apri elenco file rust.exe`', '']
    testo = '\r\n'.join(r)
    f = RADICE / 'ELENCO_MAPPE_E_PROGRAMMI.md'
    if not f.exists() or f.read_bytes().decode('utf-8') != testo:
        f.write_text(testo, encoding='utf-8', newline='')
        print('Scritto %s' % f)
    return mappe, [x[3] for x in sorted(righe)]

# ---- NOMI CERTI: elenchi .html, .exe e .git navigabili (richiesta dell'utente, 2026-12-19; 97_REGOLE\\REGOLE.md, regola 4.6)
def pagina_nomi_certi():
    """Pagina SERVIZI > NOMI CERTI: le tre tabelle dei nomi certi (MAPPE .html, PROGRAMMI .exe, REPOSITORY .git),
    lette dagli stessi dati di ELENCO_MAPPE_E_PROGRAMMI.md e REPOSITORY_GITHUB.md (nessuna copia a mano).
    Ogni mappa si apre nella mappa generale (livello) o come file; ogni repository apre la sua pagina di GitHub."""
    mappe, programmi = scrivi_elenchi_md()
    repo = scrivi_repository_md()
    e = lambda t: html.escape(t, quote=False)
    chiavi = lambda *k: '<p><b>Per aprire questa tabella:</b> %s</p>' % ' &middot; '.join('<code>%s</code>' % e(x) for x in k)
    h = ['<p>Ci si riferisce a mappe, programmi e repository <b>solo con questi nomi</b>: MAPPA = <code>.html</code>, PROGRAMMA = <code>.exe</code>, '
         'REPOSITORY = <code>.git</code>; la parola &quot;master&quot; non si usa pi&ugrave; '
         '(<a href="#97_REGOLE@REGOLE~%s">regola 4.6</a>). Pagina <b>generata</b> come <code>ELENCO_MAPPE_E_PROGRAMMI.md</code> e '
         '<code>REPOSITORY_GITHUB.md</code>: si aggiorna da sola. Chiave per la regola: <code>apri nomi certi</code> &middot; <code>apri regola nomi</code>.</p>' % slug(
             next((r[4] for r in regole_numerate() if r[0] == '4.6'), 'Nomi certi')),
         '<h2 id="h-elenco-html">ELENCO DEI FILE .html (MAPPE)</h2>',
         '<p class="mut">Pagine HTML generate: si aprono nel browser e si leggono, non lavorano sui dati. Clic sul nome = il livello nella mappa generale; &quot;file&quot; = apre la sua mappa.</p>',
         '<table><thead><tr><th>Nome del file</th><th>Attivit&agrave; (in breve)</th><th>Dove sta</th><th>Come si apre</th></tr></thead><tbody>']
    for nome, cosa, dove, come in mappe:
        if dove == '01_MAPPE':
            nm = '<a href="#"><b><code>%s</code></b></a>' % e(nome)
        else:
            nm = '<a href="#%s"><b><code>%s</code></b></a> <a class="mut" href="../%s/%s">file</a>' % (dove, e(nome), dove, nome)
        h.append('<tr><td>%s</td><td>%s</td><td><code>%s\\</code></td><td>%s</td></tr>' % (nm, e(cosa), e(dove), inline(come)))
    h += ['</tbody></table>', chiavi('apri elenco .html', 'apri file .html', 'apri elenco file .html'),
          '<h2 id="h-elenco-exe">ELENCO DEI FILE .exe (PROGRAMMI)</h2>',
          '<p class="mut">Eseguibili Rust: si compilano e si avviano, lavorano sui dati (<code>98_TARGET\\debug\\</code> prova, <code>98_TARGET\\release\\</code> definitivo). Clic sul crate = la sua cartella nella mappa.</p>',
          '<table><thead><tr><th>Nome del file</th><th>Attivit&agrave; (in breve)</th><th>Crate (cartella)</th><th>Compilato</th><th>Come si avvia</th></tr></thead><tbody>']
    for nome, cosa, crate, rel, fatti, avvio in programmi:
        dest = rel.replace('\\', '/').split('/')[-1]
        cr = ('<a href="#%s"><code>%s</code></a>' % (dest, e(crate))) if dest in byid else '<code>%s</code>' % e(crate)
        h.append('<tr><td><b><code>%s</code></b></td><td>%s</td><td>%s (<code>%s\\</code>)</td><td>%s</td><td>%s</td></tr>' % (
            e(nome), e(cosa), cr, e(rel), e(fatti), inline(avvio)))
    h += ['</tbody></table>', '<p class="mut">I micro senza <code>.exe</code> sono librerie: si usano dentro <code>programma_generale.exe</code>.</p>',
          chiavi('apri elenco rust.exe', 'apri file rust.exe', 'apri elenco file rust.exe'),
          '<h2 id="h-elenco-repository">ELENCO DELLE REPOSITORY .git (GITHUB)</h2>',
          '<p class="mut">NRO = numero del livello (0 = radice); da 101 le path fuori da RUST_PROJECT. Clic sull\'indirizzo = pagina su GitHub (le private solo con il proprio accesso); clic sul codice = il livello nella mappa. Stato locale e push nella pagina <a href="#_s_git">GIT E REPOSITORY</a>.</p>',
          '<table><thead><tr><th>NRO</th><th>Codice</th><th>HTTPS</th><th>Visibilit&agrave;</th><th>Attivit&agrave; (in sintesi)</th><th>Path</th></tr></thead><tbody>']
    for n, cod, cartella, nome, o, vis, att, path in repo:
        url = o[:-4] if o.endswith('.git') else o
        link = ('<a href="%s" target="_blank" rel="noopener">%s</a>' % (html.escape(url), e(url))) if url.startswith('http') else '<code>%s</code> (non ancora su GitHub)' % e(nome)
        codice = '<a href="#%s"><b>%s</b></a>' % (cartella, e(cod)) if cartella in byid else '<b>%s</b>' % e(cod)
        h.append('<tr><td>%d</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td><code>%s</code></td></tr>' % (n, codice, link, vis if vis == 'pubblica' else '<b>%s</b>' % vis, e(att), e(path)))
    h += ['</tbody></table>', chiavi('apri elenco repository', 'apri file .git', 'apri elenco file .git')]
    # i sinonimi stanno in una pagina sola, SERVIZI › SINONIMI (utente, 2026-12-20): qui solo il rimando
    h += ['<h2 id="h-sinonimi">SINONIMI</h2>',
          '<p>Tutti i sinonimi della ricerca, numerati, nella pagina <a href="#_s_sinonimi"><b>SERVIZI › SINONIMI</b></a> (in fondo ai SERVIZI).</p>',
          chiavi('apri nomi certi', 'mappa nomi')]
    return '\n'.join(h)

servizi.append(('_s_nomi', 'NOMI CERTI', 'elenchi dei nomi certi: MAPPE .html, PROGRAMMI .exe, REPOSITORY .git (regola 4.6), navigabili', pagina_nomi_certi()))

servizi.append(('_s_codice', 'DOCUMENTAZIONE CODICE RUST', 'spiegazione di tutto il codice Rust: crate, file, funzioni e strutture, dai commenti /// del codice', pagina_libreria_codice()))
servizi.append(('_s_catalogo', 'CATALOGO CODICI', 'tutti i progetti e i micro', pannello_catalogo()))
# la tabella di riferimento (_s_rif) si costruisce dopo l'indice
# ------------------------------------------------------------------ indice di ricerca (tabella di riferimento)
def parole_di(*testi):
    s = ' '.join(t for t in testi if t).lower()
    return ' '.join(sorted(set(w for w in re.split(r'[^a-z0-9àèéìòù]+', s) if w)))

# chiave di un sinonimo (utente, 2026-12-20): il progetto a cui si riferisce, con il numero del livello, per la ricerca
# veloce (scrivendo 05 escono i sinonimi del condominio). Si ricava da dove porta: 05_COND/... = 05 COND. SERVIZI della
# mappa, regole (97_REGOLE) e programma (99_PROG) = 99 PROG, cioè RUST o PROGETTO RUST, divisa con gli stessi numeri dei
# capitoli di REGOLE.md (99.1 NAVIGATORE, 99.2 PROCESSO, ...); 99.0 GENERALE = i documenti del progetto.
NOME_RUST = 'RUST, PROGETTO RUST'
# capitolo delle regole di ogni destinazione della chiave 99 che non è una regola numerata (REGOLE~k-m-... dice da sé)
CAPITOLO_DI = {'_s_navigatore': '1', '_s_git': '2', '_s_rif': '2', '99_PROG': '2', '97_REGOLE@PROCESSO': '2',
               '_s_codice': '3', '_s_clippy': '3', '97_REGOLE@RUST': '3',
               '_s_nomi': '4', '_s_catalogo': '4', '_s_sinonimi': '4', '97_REGOLE@NOMI': '4', '97_REGOLE@DIPENDENZE': '4',
               '97_REGOLE@ACCESS': '5', '_s_sqlite': '6', '_s_egui': '7', '_s_crate_di_base': '7'}

def capitolo_rust(dest):
    """(numero, nome) del capitolo di REGOLE.md a cui appartiene una destinazione della chiave 99; ('0', 'GENERALE')
    per CLAUDE, TODO, DONE, README, PIANO, REGOLE e tutto ciò che non ha un capitolo."""
    m = re.search(r'@REGOLE~(\d+)-', dest)
    num = m.group(1) if m else CAPITOLO_DI.get(dest, CAPITOLO_DI.get(dest.split('@~')[0], '0'))
    nomi = {r[0]: r[1] for r in regole_numerate() if r[3]}
    return (num, nomi.get(num, 'GENERALE').upper())

def chiave_di(dest):
    """(numero, sigla, nome) della chiave del sinonimo che porta a `dest`; per la 99 il numero ha il capitolo (`99.2`)."""
    primo = dest.partition('@')[0].split('/')[0]
    m = re.match(r'^(\d\d)_([A-Z0-9]+)$', primo)
    if not m or primo in ('97_REGOLE', '99_PROG'):
        cap, nome = capitolo_rust(dest)
        return ('99.' + cap, 'PROG', '%s › %s %s' % (NOME_RUST, cap, nome))
    nome = (byid[primo]['d'] if primo in byid else '') or primo
    return (m.group(1), m.group(2), nome.strip().rstrip('.'))

def costruisci_indice(ids_livelli, con_servizi):
    ind = []
    padre = {}
    for n in ordine:
        for f in n['f']: padre[f] = n['id']
    def etichetta(i):
        c = []
        while i: c.insert(0, byid[i]['t']); i = padre.get(i)
        return ' › '.join(c)
    sel = set()
    def aggiungi(i):
        sel.add(i)
        for f in byid[i]['f']: aggiungi(f)
    for i in ids_livelli: aggiungi(i)
    for n in ordine:
        if n['id'] not in sel: continue
        e = etichetta(n['id'])
        ind.append({'id': n['id'], 'tab': '', 'l': e, 'p': parole_di(n['id'], n['t'], n['d'], n['crate'], n['stato']), 'w': 40})
        for d in n['docs']:
            ind.append({'id': n['id'], 'tab': d[0], 'l': e + ' › ' + d[0], 'p': parole_di(n['t'], d[0]), 'w': 0})
    if con_servizi:
        for sid, titolo, desc, _ in servizi + [('_s_rif', 'RIFERIMENTI', 'tabella di riferimento: menu, sottomenu e parole chiave', ''),
                                               ('_s_sinonimi', 'SINONIMI', DESC_SINONIMI, '')]:
            ind.append({'id': sid, 'tab': '', 'l': 'SERVIZI › ' + titolo, 'p': parole_di(titolo, desc), 'w': 40})
        for c, f in file_rust():   # ogni file della documentazione del codice: la ricerca porta alla sua spiegazione
            rel = str(f.relative_to(RADICE))
            nomi = ' '.join(re.findall(r'(?:fn|struct|enum|const|static|trait|type)\s+([A-Za-z_]\w*)', leggi(f)))
            ind.append({'id': '_s_codice', 'tab': '~' + slug(c + ' ' + rel), 'l': 'SERVIZI › DOCUMENTAZIONE CODICE RUST › ' + c + ' › ' + f.name,
                        'p': parole_di(c, f.stem, nomi), 'w': 5})
        for nome, f, link in fonti_regole():   # ogni argomento delle regole: la ricerca porta alla sezione
            i, _, tab = link[1:].partition('@')
            elenco = [(r[4], 0) for r in regole_numerate()] if nome == 'REGOLE' else sezioni_md(leggi(f))
            for titolo, _ in elenco:
                ind.append({'id': i, 'tab': tab + '~' + slug(titolo), 'l': ('SERVIZI › CLAUDE' if nome == 'CLAUDE' else '97_REGOLE › ' + nome) + ' › ' + titolo,
                            'p': parole_di(nome, titolo), 'w': 5})
    for parola, dest, nota in parole:
        i, _, tab = dest.partition('@')
        if con_servizi and i.startswith('_s_'):
            tit = {s[0]: s[1] for s in servizi}.get(i, 'SINONIMI' if i == '_s_sinonimi' else 'RIFERIMENTI')
            lab = 'SERVIZI › ' + tit
        elif i in sel:
            lab = etichetta(i) + (' › ' + tab if tab else '')
        else:
            continue
        num, sigla, nome = chiave_di(dest)
        ind.append({'id': i, 'tab': tab, 'l': lab, 'p': parole_di(parola, num, sigla, nome), 'w': 100,
                    'n': '%s %s · parola chiave: %s' % (num, sigla, parola) + (' - ' + nota if nota else '')})
    # le destinazioni delle parole chiave devono esistere
    return ind

DESC_SINONIMI = 'griglia numerata dei sinonimi della ricerca veloce (mappa e programma generale): doppio clic = destinazione'

def pagina_sinonimi():
    """Pagina SERVIZI > SINONIMI (utente, 2026-12-20): sinonimi **divisi per chiave**, cioè il progetto a cui si
    riferiscono, con il numero del livello (`05 COND`, `06 LLPP`, `99 PROG` = RUST, PROGETTO RUST; `chiave_di`); in
    ogni chiave una riga numerata per destinazione (`05.1`, `05.2`) con i suoi sinonimi e la descrizione, letti da
    01_MAPPE\\parole_chiave.csv (un sinonimo nuovo si aggiunge solo lì). Casella che filtra per parte di parola, numero
    o chiave; clic sul nome o doppio clic sulla riga = si va alla destinazione."""
    cerca = ("var q=this.value.toLowerCase();document.querySelectorAll('tr.sn').forEach("
             "function(r){r.style.display=r.textContent.toLowerCase().indexOf(q)<0?'none':''})")
    titoli = {sv[0]: sv[1] for sv in servizi}
    titoli.update({'_s_rif': 'RIFERIMENTI', '_s_sinonimi': 'SINONIMI'})
    gruppi = {}   # destinazione -> (sinonimi, note), nell'ordine del file
    for parola, dest, nota in parole:
        g = gruppi.setdefault(dest, ([], []))
        if parola not in g[0]: g[0].append(parola)
        if nota and nota not in g[1]: g[1].append(nota)
    def menu_di(dest):
        # percorso del menu a cui porta un sinonimo, come si legge nell'albero della mappa
        i, _, tab = dest.partition('@')
        t = 'SERVIZI › ' + titoli.get(i, i) if i.startswith('_s_') else ' › '.join(i.split('/'))
        return t + (' › ' + tab.lstrip('~').replace('~', ' › ').replace('-', ' ') if tab else '')
    chiavi_g = {}   # chiave -> destinazioni, nell'ordine del file
    for dest in gruppi:
        chiavi_g.setdefault(chiave_di(dest), []).append(dest)
    h = ['<p><b>Sinonimi</b> della ricerca veloce, <b>divisi per chiave</b>: il progetto a cui si riferiscono, con il numero '
         'del livello (<code>05 COND</code> condominio, <code>98 TARGET</code>; <code>99 PROG</code> RUST e PROGETTO RUST per regole, SERVIZI e programma, '
         'divisa con i numeri dei capitoli delle regole: <code>99.1</code> NAVIGATORE, <code>99.2</code> PROCESSO, ... <code>99.0</code> GENERALE). '
         'Ogni parola della riga porta allo stesso punto; nella casella in alto a sinistra della mappa si trovano anche con il '
         'numero o il nome della chiave (<code>05</code>, <code>condominio</code>, <code>rust</code>). '
         '<b>Doppio clic su una riga</b> = si va alla destinazione. Letti da <code>01_MAPPE\\parole_chiave.csv</code>: '
         'un sinonimo nuovo si aggiunge solo l&igrave;; la chiave si ricava da dove porta. Pagina <b>generata</b>.</p>',
         '<p><input type="search" placeholder="cerca: parola, numero (05) o chiave (condominio, rust)" oninput="%s" class="filtro"></p>' % html.escape(cerca),
         '<h2 id="h-griglia">GRIGLIA: NRO, SINONIMO, MENU</h2>',
         '<p>Il numero o il sinonimo bastano per aprire il menu: in Claude <code>apri repository</code> o <code>apri sinonimo 5</code>; qui clic sul menu o doppio clic sulla riga.</p>',
         '<table><thead><tr><th style="width:60px">NRO</th><th>SINONIMO</th><th>MENU</th></tr></thead><tbody>',
         ''.join('<tr class="sn" style="cursor:pointer" ondblclick="location.hash=\'%s\'"><td>%d</td><td><code>%s</code></td><td><a href="#%s">%s</a></td></tr>' % (
             html.escape(dest), n, html.escape(parola), html.escape(dest), html.escape(menu_di(dest))) for n, (parola, dest, _) in enumerate(parole, 1)),
         '</tbody></table><h2 id="h-per-chiave">GLI STESSI SINONIMI, DIVISI PER CHIAVE</h2>',
         '<table id="tab-sinonimi"><thead><tr><th style="width:60px">N.</th><th style="width:28%%">Dove porta (doppio clic)</th>'
         '<th>Sinonimi (chiavi di ricerca)</th><th style="width:28%%">Descrizione</th></tr></thead><tbody>']
    for (num, sigla, nome) in sorted(chiavi_g):
        etichetta = '%s %s · %s' % (num, sigla, nome)
        # riga della chiave: in grassetto; resta visibile con il filtro se il filtro è sulla chiave
        h.append('<tr class="sn" style="background:var(--bg);font-weight:bold"><td>%s</td><td colspan="3">%s</td></tr>' % (
            num, html.escape(etichetta)))
        for n, dest in enumerate(chiavi_g[(num, sigla, nome)], 1):
            chiavi_d, note = gruppi[dest]
            titolo = menu_di(dest)
            h.append('<tr class="sn" style="cursor:pointer" title="doppio clic: %s" ondblclick="location.hash=\'%s\'">'
                     '<td>%s.%d</td><td><a href="#%s"><b>%s</b></a><br><span class="mut">%s</span></td><td>%s</td><td>%s</td></tr>' % (
                         html.escape(titolo), html.escape(dest), num, n, html.escape(dest), html.escape(titolo), html.escape(etichetta),
                         ' &middot; '.join('<code>%s</code>' % html.escape(x) for x in chiavi_d), html.escape('; '.join(note))))
    h += ['</tbody></table>', '<p class="mut">%d chiavi, %d destinazioni, %d sinonimi.</p>' % (len(chiavi_g), len(gruppi), len(parole))]
    return '\n'.join(h)

def pagina_riferimenti(ind):
    h = ['<p>Tabella di riferimento: ogni menu e sottomenu con le sue parole chiave. La casella in alto a sinistra cerca qui dentro. Le parole scelte a mano stanno in <code>01_MAPPE\\parole_chiave.csv</code>.</p>',
         '<p><input id="filtro-rif" type="search" placeholder="Filtra la tabella..." class="filtro"></p>',
         '<table id="tab-rif"><thead><tr><th>Percorso</th><th>Parole chiave</th><th>Tipo</th></tr></thead><tbody>']
    for e in sorted(ind, key=lambda x: (x['l'])):
        dest = e['id'] + ('@' + e['tab'] if e['tab'] else '')
        h.append('<tr><td><a href="#%s">%s</a></td><td>%s</td><td>%s</td></tr>' % (dest, html.escape(e['l']), html.escape(e['p']), 'parola chiave' if e['w'] == 100 else ('scheda' if e['tab'] else 'menu')))
    return '\n'.join(h + ['</tbody></table>'])

for parola, dest, nota in parole:
    i = dest.partition('@')[0]
    if i not in byid and not i.startswith('_s_'):
        avviso('parole_chiave.csv: destinazione inesistente "%s" (parola "%s")' % (dest, parola))

MODELLO = (CARTELLA_MP / 'modello_mappa.html').read_text(encoding='utf-8')
if '__DATI__' not in MODELLO:
    log('ERRORE: modello_mappa.html senza segnaposto __DATI__'); sys.exit(2)

def indirizzi_regole():
    """{numero: sezione} di ogni regola (2.5) e di ogni sua riga (2.5.9): da qui la pagina fa i collegamenti (regola 2.8.9)."""
    d = {n: slug(titolo) for n, _t, _s, cap, titolo in regole_numerate() if not cap}
    for n in re.findall(r'^\| (\d+\.\d+\.\d+) \|', leggi(REGOLE_MD).replace('\r\n', '\n'), re.M):
        d[n] = 'r' + n.replace('.', '-')
    return d

def scrivi(percorso, titolo, nodi_sel, menu, home_html, indice, servizi_sel):
    dati = {'titolo': titolo, 'generato': datetime.datetime.now().strftime('%Y-%m-%d %H:%M'), 'nodi': nodi_sel, 'menu': menu,
            'servizi': servizi_sel, 'home': home_html, 'indice': indice,
            'regole': indirizzi_regole() if percorso == USCITA else {}}   # le regole stanno solo nella mappa generale
    js = json.dumps(dati, ensure_ascii=False).replace('</', '<\\/')
    percorso.write_text(MODELLO.replace('__DATI__', js), encoding='utf-8')
    log('scritto %s (%.0f KB)' % (percorso.relative_to(RADICE), percorso.stat().st_size / 1024))

def riquadro_sezione(nome, inizio, pagina):
    """Una sezione di un .md in un riquadro della HOME: Principi di CLAUDE.md, Schema di lavoro di REGOLE.md (regola 4.8)."""
    s = sezione_md(nome, inizio)
    if not s: return ''
    return ('<div style="border:1px solid var(--linea);border-left:5px solid var(--acc);background:var(--pan);border-radius:6px;padding:4px 18px;margin:0 0 16px">'
            '<h2>%s</h2>%s<p class="mut">Dalla sezione %s di <a href="#%s">%s</a>: si modifica solo lì.</p></div>' % (
                html.escape(s[0]), md(s[1]), html.escape(inizio), pagina, nome.split('/')[-1]))

def home_generale():
    h = [riquadro_sezione('97_REGOLE/REGOLE.md', 'Schema di lavoro', '_s_regole'), riquadro_sezione('CLAUDE.md', 'Principi', '_s_claude'),
         '<p>Mappa generale di <b>RUST_PROJECT</b>. A sinistra i progetti, in fondo i <b>SERVIZI</b>. In alto a sinistra la casella di ricerca: scrivi una parte di parola (<code>01</code>, <code>regole</code>, <code>claude</code>) e scegli.</p>',
         '<table><thead><tr><th>Menu</th><th>Descrizione</th></tr></thead><tbody>']
    for i in top_ids:
        h.append('<tr><td><a href="#%s">%s</a></td><td>%s</td></tr>' % (i, i, html.escape(byid[i]['d'])))
    h.append('<tr><td><a href="#_servizi">SERVIZI</a></td><td>TODO, DONE, CLAUDE, NAVIGATORE, README, piano, indici, INDICE PER ARGOMENTO, SQLite, EGUI_CUSTOM, CLIPPY, REGOLE, DOCUMENTAZIONE CODICE RUST, catalogo, riferimenti, SINONIMI</td></tr></tbody></table>')
    return '\n'.join(h)

# --- generale
ind_gen = costruisci_indice(top_ids, True)
servizi.append(('_s_rif', 'RIFERIMENTI', 'tabella di riferimento: menu, sottomenu e parole chiave', pagina_riferimenti(ind_gen)))
# in fondo ai SERVIZI la griglia numerata dei sinonimi (utente, 2026-12-20)
servizi.append(('_s_sinonimi', 'SINONIMI', DESC_SINONIMI, pagina_sinonimi()))
serv_dati = [{'id': s[0], 't': s[1], 'd': s[2], 'pagina': s[3]} for s in servizi]
scrivi(USCITA, 'MAPPA - RUST_PROJECT', ordine, top_ids + ['_servizi'], home_generale(), ind_gen, serv_dati)

# --- una mappa di livello per ogni progetto di primo livello (dentro la sua cartella)
for tid in top_ids:
    if tid == '01_MAPPE': continue
    sub = []
    def raccogli(i):
        sub.append(byid[i])
        for f in byid[i]['f']: raccogli(f)
    raccogli(tid)
    home = '<p>Mappa di livello di <b>%s</b>: %s. La mappa generale è in <code>01_MAPPE\\MAPPA_GENERALE.html</code>.</p>' % (tid, html.escape(byid[tid]['d']))
    scrivi(Path(byid[tid]['p']) / ('MAPPA_%s.html' % tid), 'MAPPA - ' + tid, sub, [tid], home, costruisci_indice([tid], False), [])


log('avvisi: %d' % AVVISI[0])
log('ESITO: ' + ('OK' if AVVISI[0] == 0 else 'OK CON AVVISI'))
