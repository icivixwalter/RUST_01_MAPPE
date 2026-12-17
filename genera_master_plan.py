# -*- coding: utf-8 -*-
"""Genera il master plan di RUST_PROJECT.

Uso:  python 01_MASTER_PLAN\\genera_master_plan.py
Produce, da una sola lettura del disco:
  - 01_MASTER_PLAN\\MASTER_PLAN.html        il master plan GENERALE: un solo file HTML con tutti i progetti e i SERVIZI;
  - <NN_PROGETTO>\\MASTER_PLAN_<NN_PROGETTO>.html   il micro master plan di ogni progetto (es. 04_CASA\\MASTER_PLAN_04_CASA.html),
    con i soli menu di quel progetto e dei suoi micro.
Fonti (lette, mai modificate): 03_CODICI\\CODICI.csv, CLAUDE.md / TODO.md / DONE.md della radice, TODO_<cartella>.md / DONE_<cartella>.md / README_*.MD / CODICI_*.MD di ogni livello,
97_REGOLE\\*.md, PIANO_PROGETTO_RUST.md, README_RUST_PROJECT.MD, 01_MASTER_PLAN\\parole_chiave.csv (parole chiave scelte a mano).
Non entrano mai: BAT, LOG, SALVATAGGI, ACCESS e il README personale. 98_TARGET entra come nodo di sola spiegazione (scheda RUOLO da 97_REGOLE\PROCESSO.md).
I file generati NON si modificano a mano e NON vanno su git. Link diretto a una pagina:  MASTER_PLAN.html#04_CASA/04_AUTO@TODO
Log: LOG\\MASTER_PLAN\\MP_<data_ora>_LOG.txt. Uscita: 0 OK, 2 errore.
"""
import csv, datetime, html, json, re, sys, unicodedata
from pathlib import Path

RADICE = Path(__file__).resolve().parent.parent
CARTELLA_MP = Path(__file__).resolve().parent
USCITA = CARTELLA_MP / 'MASTER_PLAN.html'
STAMP = datetime.datetime.now().strftime('%Y-%m-%d_%H-%M-%S')
LOGDIR = RADICE / 'LOG' / 'MASTER_PLAN'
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
          '07': '#9B51E0', '08': '#F06292', '09': '#56CCF2', '96': '#BDBDBD', '97': '#4F4F4F', '98': '#795548', '99': '#16A085'}
COLORE_SERVIZI = '#37474f'
DESC_TOP = {'01_MASTER_PLAN': 'master plan HTML', '02_BASE': 'librerie comuni', '03_CODICI': 'catalogo dei codici',
            '96_LIB': 'librerie di servizio', '97_REGOLE': 'regole in dettaglio', '98_TARGET': 'build di Cargo (fuori da git)', '99_MASTER': 'master finale di consegna'}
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
                return [c.strip() for c in x.split('|')]
            testa = celle(r); i += 2; corpo = []
            while i < n and righe[i].strip().startswith('|'):
                corpo.append(celle(righe[i])); i += 1
            h = '<table><thead><tr>%s</tr></thead><tbody>' % ''.join('<th>%s</th>' % inline(c) for c in testa)
            for c in corpo: h += '<tr>%s</tr>' % ''.join('<td>%s</td>' % inline(x) for x in c)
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
    m = re.search(r'^## %s[^\n]*\n(.*?)(?=^## |\Z)' % re.escape(titolo), testo, re.S | re.M)
    return m.group(1) if m else ''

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
    avviso('CODICI.csv non trovato: il catalogo non entra nel master plan')

parole = []   # (parola, destinazione, nota)
pc = CARTELLA_MP / 'parole_chiave.csv'
if pc.exists():
    with open(pc, encoding='utf-8-sig', newline='') as f:
        for r in csv.DictReader(f, delimiter=';'):
            if r.get('Parola') and r.get('Destinazione'):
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

def documenti(dirp, rel):
    docs = []
    if rel == '98_TARGET':   # build di Cargo: nessun .md proprio, la spiegazione sta in PROCESSO.md
        t = sezione(leggi(RADICE / '97_REGOLE' / 'PROCESSO.md'), '98_TARGET')
        return [['RUOLO', md(t)]] if t else docs
    def aggiungi(nome, file):
        if file.exists(): docs.append([nome, md(leggi(file))])
    if rel.split('/')[0] == '97_REGOLE' and '/' not in rel:
        for f in sorted(dirp.glob('*.md')): aggiungi(f.stem, f)
    else:
        aggiungi('TODO', file_livello(dirp, 'TODO')); aggiungi('DONE', file_livello(dirp, 'DONE'))
        for f in sorted(dirp.glob('README_*.MD')) + sorted(dirp.glob('README_*.md')): aggiungi('README', f)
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
    fl = sorted(p.name for p in dirp.iterdir() if p.is_file() and not p.name.upper().startswith('MASTER_PLAN'))[:40]
    if fl: h.append('<h3>File</h3><p class="mut">%s</p>' % html.escape('  '.join(fl)))
    return '\n'.join(h)

def costruisci(dirp, rel):
    figli = [costruisci(d, d.name if rel == '' else rel + '/' + d.name) for d in sottocartelle(dirp, rel)]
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
log('livelli e micro nel master plan: %d (progetti di primo livello: %d)' % (len(ordine), len(top_ids)))

# ------------------------------------------------------------------ pagine dei SERVIZI (solo nel generale)
def pagina_riga(rif, titolo, f):
    return (rif, titolo, f)

def indice_todo():
    h = ['<p>Attività in corso e prossimo passo di ogni livello (da <code>TODO.md</code> e <code>TODO_&lt;cartella&gt;.md</code>).</p>',
         '<table><thead><tr><th>Livello</th><th>Attive</th><th>Prossimo da fare</th></tr></thead><tbody>']
    elenco = [('_s_todo', 'RUST_PROJECT (generale)', RADICE)] + [(n['id'] + '@TODO', n['t'], Path(n['p'])) for n in ordine]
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
    elenco = [('_s_done', 'RUST_PROJECT (generale)', RADICE)] + [(n['id'] + '@DONE', n['t'], Path(n['p'])) for n in ordine]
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

def repo_di(r):
    # repository GitHub di una riga del catalogo: un macro ha la sua, un micro sta dentro quella del suo macro (decisione del 2026-12-16)
    if not r['IdPadre']: return '<code>RUST_%s_%s</code>' % (r['Livello'], r['Codice'])
    mac = next((x for x in righe_cat if x['Cartella'] == r['Cartella'].split('\\')[0]), None)
    return ('dentro <code>RUST_%s_%s</code>' % (mac['Livello'], mac['Codice'])) if mac else '-'

SERVIZI_REPO = ['01_MASTER_PLAN', '03_CODICI', '95_HASH']   # repository di servizio fuori dal catalogo (PROCESSO.md, sezione Git)

def origin_di(cartella):
    # indirizzo di origin letto da .git/config della cartella (sola lettura); '' se non c'e' la repository o il remote
    cfg = RADICE / cartella / '.git' / 'config' if cartella else RADICE / '.git' / 'config'
    if not cfg.exists(): return None
    m = re.search(r'\[remote "origin"\][^\[]*?url\s*=\s*(\S+)', cfg.read_text(encoding='utf-8', errors='replace'))
    return m.group(1) if m else ''

def pagina_git():
    # regole di git, file hash e salvataggi (scritte una sola volta in PROCESSO.md) + tabella delle repository con lo stato locale
    proc = leggi(RADICE / '97_REGOLE' / 'PROCESSO.md')
    righe = [('RUST_PROJECT', 'radice', '.', '.')]
    righe += [('RUST_' + c, 'servizio', c, c) for c in SERVIZI_REPO if (RADICE / c).exists()]
    for r in righe_cat:
        if r['IdPadre']: continue   # i micro stanno nella repository del loro macro
        dentro = [x['Codice'] for x in righe_cat if x['Cartella'].startswith(r['Cartella'] + '\\')]
        righe.append(('RUST_%s_%s' % (r['Livello'], r['Codice']), 'macro' + (' (micro dentro: %s)' % ', '.join(dentro) if dentro else ''), r['Cartella'].replace('\\', '/'), r['Cartella'].replace('\\', '/')))
    t = ['<p>Una repository per ogni macro, con dentro i suoi micro (decisione del 2026-12-16), piu\' la radice e i servizi. Tutte si chiamano <code>RUST_...</code> (regola del prefisso). Lo stato qui sotto e\' letto dal disco quando si genera il master plan (<code>.git</code> presente, <code>origin</code> impostato), non dice se il push e\' stato fatto.</p>',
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
    corpo = ''.join(t)
    for titolo in ('Git', 'File hash di controllo', 'Salvataggi locali'):
        sez = sezione(proc, titolo) or ''
        if not sez:
            m = re.search(r'^## %s[^\n]*\n(.*?)(?=^## |\Z)' % re.escape(titolo), proc, re.S | re.M); sez = m.group(1) if m else ''
        corpo += '<h3>%s</h3>' % html.escape(titolo) + md(sez)
    return corpo

def tabella_menu(ids, prof=0):
    h = []
    for i in ids:
        n = byid[i]
        h.append('<tr><td style="padding-left:%dpx"><span class="pall" style="background:%s;display:inline-block"></span> <a href="#%s">%s</a></td><td>%s</td><td><code>%s</code></td><td>%s</td><td>%s</td></tr>' % (
            10 + prof * 18, n['c'], n['id'], html.escape(n['t']), html.escape(n['d']), n['crate'], n['stato'] or '', ' '.join('<a href="#%s@%s">%s</a>' % (n['id'], d[0], d[0]) for d in n['docs'])))
        h.append(tabella_menu(n['f'], prof + 1))
    return ''.join(h)

def pagina_claude():
    corpo = md(leggi(RADICE / 'CLAUDE.md')) if (RADICE / 'CLAUDE.md').exists() else '<p class="mut">CLAUDE.md non trovato.</p>'
    corpo += '<h2>Tabella dei menu</h2><p>Tutti i menu e sottomenu del master plan: clic sul nome per aprire, clic su una scheda per aprirla direttamente.</p>'
    corpo += '<table><thead><tr><th>Menu</th><th>Descrizione</th><th>Crate</th><th>Stato</th><th>Schede</th></tr></thead><tbody>%s</tbody></table>' % tabella_menu(top_ids)
    return corpo


MAX_RIGHE_AIUTO = 30   # righe massime dell'aiuto di una voce del navigatore (97_REGOLE\\NAVIGATORE.md, regola 8; 10 fino al 2026-12-17)

def pagina_navigatore():
    """Specifiche dei menu del navigatore, ricavate da BAT/NAVIGATORE.ps1 (nessuna copia a mano: si rigenera).
    Albero dei menu, tabelle per menu, raccordo voce -> file bat/script. Tutto dal codice dello script."""
    f = RADICE / 'BAT' / 'NAVIGATORE.ps1'
    if not f.exists():
        avviso('BAT\\NAVIGATORE.ps1 non trovato')
        return '<p class="mut">BAT\\NAVIGATORE.ps1 non trovato.</p>'
    testo_script = leggi(f)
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
        (regola, [righe]) oppure None se la voce non ha aiuto (97_REGOLE\\NAVIGATORE.md, regola 8)."""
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

    h = ['<p>Specifiche d\'uso dei menu del navigatore (<code>NAVIGATORE_RUST.bat</code> nella cartella madre; per aprire questo master plan: azione rapida <b>M</b> o menu <b>P</b>, voce <b>1</b>). '
         '<b>Pagina generata</b> da <code>BAT\\NAVIGATORE.ps1</code> e dalla cartella <code>BAT</code>: una voce nuova nello script compare qui alla rigenerazione (la voce <b>M</b> del navigatore rigenera da sola quando lo script è più recente). '
         'Regole e spiegazioni (a cosa serve ogni voce, debug e release, avvio del master): <a href="#97_REGOLE@NAVIGATORE">97_REGOLE &rsaquo; NAVIGATORE</a>, '
         'in particolare <a href="#97_REGOLE@NAVIGATORE~avvio-del-master-e-dei-micro">avvio del master e dei micro</a>.</p>',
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
        if a_ is None: avviso('NAVIGATORE: voce %s senza aiuto (regola 8 di 97_REGOLE\\NAVIGATORE.md)' % perc)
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
         '> **File generato** da `01_MASTER_PLAN\\genera_master_plan.py` leggendo `BAT\\NAVIGATORE.ps1`: **non si modifica a mano**. '
         'Si rigenera con il master plan (menu `P`, voce 2). Le regole del navigatore sono in `97_REGOLE\\NAVIGATORE.md`.', '',
         'Ingresso unico: `NAVIGATORE_RUST.bat` nella cartella madre. Conferma `SI`: %s.' % ('attiva' if conferma_si else 'disattivata (`$ConfermaSI = $false`)'), '',
         '## Menu principale', '', '| Lettera | Menu |', '|---|---|']
    r += ['| `%s` | %s |' % (c(k), c(t)) for k, t, _ in principale]
    r += ['', '## Tutte le voci', '', 'La colonna **Voce** dice dove si trova: `R 1` = menu `R`, voce 1; `rapida M` = azione a una lettera del menu principale; `L > cartella` = dentro una cartella del menu `L`.', '',
          '| Voce | Cosa fa | Quando compare | File | Programmi | SI | Log |', '|---|---|---|---|---|---|---|']
    for perc, (k, t, cond, an) in tutte:
        r.append('| `%s` | %s | %s | %s | %s | %s | %s |' % (c(perc.replace('›', '>')), c(t), c(cond) or 'sempre', codici(an['file']),
                 c(', '.join(an['prog'])) or '-', 'sì' if an['si'] else '-', codici(an['log'])))
    r += ['', 'File di `BAT` che il navigatore non richiama: %s.' % (codici(liberi) if liberi else 'nessuno'), '']
    # aiuto delle voci, come si legge nel navigatore con ? AIUTO DI QUESTO MENU (scritto in BAT\NAVIGATORE.ps1 con Con-Aiuto)
    senza = [p for p, _, a_ in elenco_aiuti if a_ is None]
    lunghi = [p for p, _, a_ in elenco_aiuti if a_ is not None and len(a_[1]) > MAX_RIGHE_AIUTO]
    r += ['## Aiuto delle voci', '',
          'Lo stesso testo che il navigatore mostra con `?` AIUTO DI QUESTO MENU (regola 8 di `97_REGOLE\\NAVIGATORE.md`): massimo %d righe, poi il rimando alla regola. ' % MAX_RIGHE_AIUTO +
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
    Serve a mostrare nel master plan un testo che resta scritto in un solo posto (principio 4)."""
    f = RADICE / nome
    m = re.search(r'(?ms)^## (%s[^\n]*)\n(.*?)(?=^## |\Z)' % re.escape(inizio), leggi(f)) if f.exists() else None
    if not m:
        avviso('%s: sezione "## %s" non trovata' % (nome, inizio))
        return None
    return m.group(1), m.group(2)

servizi = []   # (id, titolo, descrizione, pagina html)
def servizio_da_file(sid, titolo, desc, nome):
    f = RADICE / nome
    servizi.append((sid, titolo, desc, md(leggi(f)) if f.exists() else '<p class="mut">%s non trovato.</p>' % html.escape(nome)))
    if not f.exists(): avviso('%s non trovato' % nome)

# NOTA: il README personale (README_APPUNTI_PERSONALI.md) NON entra mai nel master plan.
servizio_da_file('_s_todo', 'TODO', 'attività e idee da finire', 'TODO.md')
servizio_da_file('_s_done', 'DONE', 'cosa è stato fatto', 'DONE.md')
servizi.append(('_s_claude', 'CLAUDE', 'regole di programmazione e tabella dei menu', pagina_claude()))
servizi.append(('_s_navigatore', 'NAVIGATORE', 'specifiche dei menu del navigatore (tasti, azioni, condizioni)', pagina_navigatore()))
servizi.append(('_s_git', 'GIT E REPOSITORY', 'repository RUST_..., commit e push collettivi o parziali, file hash, salvataggi', pagina_git()))
servizio_da_file('_s_readme', 'README_RUST_PROJECT', 'il README generale', 'README_RUST_PROJECT.MD')
servizio_da_file('_s_piano', 'PIANO', 'piano di progetto e decisioni', 'PIANO_PROGETTO_RUST.md')
servizi.append(('_s_itodo', 'INDICE TODO', 'attività di tutti i livelli', indice_todo()))
servizi.append(('_s_idone', 'INDICE DONE', 'ultime cose fatte', indice_done()))
servizio_da_file('_s_sqlite', 'SQLITE', 'database SQLite dei micro Rust (livello 50, proposta)', '97_REGOLE/SQLITE.md')
servizio_da_file('_s_egui', 'EGUI_CUSTOM', 'libreria di componenti grafici egui: elenco dei .md dei componenti con breve descrizione', '96_LIB/EGUI_CUSTOM.md')
def servizio_da_sezione(sid, titolo, desc, nome, inizio):
    s = sezione_md(nome, inizio)
    nota = '<p class="mut">Dalla sezione <b>%s</b> di <code>%s</code>: si modifica solo lì.</p>' % (html.escape(inizio), html.escape(nome.replace('/', '\\')))
    servizi.append((sid, titolo, desc, (md(s[1]) + nota) if s else '<p class="mut">Sezione non trovata.</p>'))
servizio_da_sezione('_s_clippy', 'CLIPPY', 'a cosa serve clippy, il controllore del codice Rust usato nel collaudo', '97_REGOLE/RUST.md', 'Clippy')

# ---- REGOLE IN BREVE: raccordo attivita' -> argomenti (link alla sezione) -> sintesi. Tutto letto dai .md: nessun testo copiato.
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
    """[(nome, file, link della pagina)]: CLAUDE.md della radice, poi i .md di 97_REGOLE (scheda = nome del file)."""
    out = [('CLAUDE', RADICE / 'CLAUDE.md', '#_s_claude')]
    for f in sorted((RADICE / '97_REGOLE').glob('*.md')):
        out.append((f.stem.upper(), f, '#97_REGOLE@' + f.stem.upper()))
    return out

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

def attivita_regole():
    """Dalla tabella 'Indice per argomento' di CLAUDE.md: nome del file di regole -> 'Se devi...'."""
    att = {}
    for _arg, se_devi, regola, _cod in righe_indice_argomenti():
        for nome in re.findall(r'97_REGOLE\\+(\w+)\.md', regola):
            att.setdefault(nome.upper(), []).append(se_devi)
    return att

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
    att = attivita_regole()
    h = ['<p>In alto la <b>panoramica del progetto</b> (tutte le cartelle), sotto <b>tutte le regole</b>: per ogni file l\'attivit&agrave; a cui serve, poi i suoi argomenti. '
         '<b>Clic su un argomento in blu</b> = si apre la spiegazione completa, gi&agrave; al punto giusto; a destra la sintesi (la prima frase della sezione). '
         'Pagina <b>generata</b> dai file <code>CLAUDE.md</code> e <code>97_REGOLE\\*.md</code>: non contiene testo copiato, si aggiorna da sola.</p>',
         panoramica_progetto(),
         '<h2 id="h-regole">Regole</h2>',
         '<table><thead><tr><th style="width:32%">Argomento (clic = dettaglio)</th><th>Sintesi</th></tr></thead><tbody>']
    for nome, f, link in fonti_regole():
        testo = leggi(f)
        sez = sezioni_md(testo)
        if not sez: continue
        scopo = ' · '.join(att.get(nome, [])) or ('regole generali, principi e indice' if nome == 'CLAUDE' else '')
        h.append('<tr><td colspan="2" style="background:var(--bg);padding-top:12px"><a href="%s"><b>%s</b></a> <span class="mut">%s</span></td></tr>' % (
            link, html.escape(nome), ('&mdash; se devi: ' + inline(scopo)) if scopo else ''))
        for titolo, corpo in sez:
            h.append('<tr><td style="padding-left:22px"><a href="%s~%s">%s</a></td><td>%s</td></tr>' % (
                link, slug(titolo), inline(titolo), html.escape(sintesi(corpo))))
    return '\n'.join(h + ['</tbody></table>'])

servizi.append(('_s_argomenti', 'INDICE PER ARGOMENTO', 'tabella unica degli argomenti: regola, codice, sezioni di DONE e TODO', pagina_indice_argomenti()))
servizi.append(('_s_regole', 'REGOLE IN BREVE', 'panoramica del progetto (tutte le cartelle) e di tutte le regole: argomenti cliccabili e sintesi', pagina_regole_breve()))

# ---- DOCUMENTAZIONE CODICE RUST: la spiegazione del codice, letta dai commenti //! e /// dei file .rs (97_REGOLE\RUST.md, Commenti)
CARTELLE_ESCLUSE_RS = {'98_TARGET', 'SALVATAGGI', 'LOG', 'ACCESS', 'BAT', '.git', 'target'}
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

servizi.append(('_s_codice', 'DOCUMENTAZIONE CODICE RUST', 'spiegazione di tutto il codice Rust: crate, file, funzioni e strutture, dai commenti /// del codice', pagina_libreria_codice()))
servizi.append(('_s_catalogo', 'CATALOGO CODICI', 'tutti i progetti e i micro', pannello_catalogo()))
# la tabella di riferimento (_s_rif) si costruisce dopo l'indice
# ------------------------------------------------------------------ indice di ricerca (tabella di riferimento)
def parole_di(*testi):
    s = ' '.join(t for t in testi if t).lower()
    return ' '.join(sorted(set(w for w in re.split(r'[^a-z0-9àèéìòù]+', s) if w)))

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
        for sid, titolo, desc, _ in servizi + [('_s_rif', 'RIFERIMENTI', 'tabella di riferimento: menu, sottomenu e parole chiave', '')]:
            ind.append({'id': sid, 'tab': '', 'l': 'SERVIZI › ' + titolo, 'p': parole_di(titolo, desc), 'w': 40})
        for c, f in file_rust():   # ogni file della documentazione del codice: la ricerca porta alla sua spiegazione
            rel = str(f.relative_to(RADICE))
            nomi = ' '.join(re.findall(r'(?:fn|struct|enum|const|static|trait|type)\s+([A-Za-z_]\w*)', leggi(f)))
            ind.append({'id': '_s_codice', 'tab': '~' + slug(c + ' ' + rel), 'l': 'SERVIZI › DOCUMENTAZIONE CODICE RUST › ' + c + ' › ' + f.name,
                        'p': parole_di(c, f.stem, nomi), 'w': 5})
        for nome, f, link in fonti_regole():   # ogni argomento delle regole: la ricerca porta alla sezione
            i, _, tab = link[1:].partition('@')
            for titolo, _ in sezioni_md(leggi(f)):
                ind.append({'id': i, 'tab': tab + '~' + slug(titolo), 'l': ('SERVIZI › CLAUDE' if nome == 'CLAUDE' else '97_REGOLE › ' + nome) + ' › ' + titolo,
                            'p': parole_di(nome, titolo), 'w': 5})
    for parola, dest, nota in parole:
        i, _, tab = dest.partition('@')
        if con_servizi and i.startswith('_s_'):
            tit = {s[0]: s[1] for s in servizi}.get(i, 'RIFERIMENTI')
            lab = 'SERVIZI › ' + tit
        elif i in sel:
            lab = etichetta(i) + (' › ' + tab if tab else '')
        else:
            continue
        ind.append({'id': i, 'tab': tab, 'l': lab, 'p': parole_di(parola), 'w': 100, 'n': 'parola chiave: ' + parola + (' - ' + nota if nota else '')})
    # le destinazioni delle parole chiave devono esistere
    return ind

def pagina_riferimenti(ind):
    h = ['<p>Tabella di riferimento: ogni menu e sottomenu con le sue parole chiave. La casella in alto a sinistra cerca qui dentro. Le parole scelte a mano stanno in <code>01_MASTER_PLAN\\parole_chiave.csv</code>.</p>',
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

MODELLO = (CARTELLA_MP / 'master_plan_modello.html').read_text(encoding='utf-8')
if '__DATI__' not in MODELLO:
    log('ERRORE: master_plan_modello.html senza segnaposto __DATI__'); sys.exit(2)

def scrivi(percorso, titolo, nodi_sel, menu, home_html, indice, servizi_sel):
    dati = {'titolo': titolo, 'generato': datetime.datetime.now().strftime('%Y-%m-%d %H:%M'), 'nodi': nodi_sel, 'menu': menu,
            'servizi': servizi_sel, 'home': home_html, 'indice': indice}
    js = json.dumps(dati, ensure_ascii=False).replace('</', '<\\/')
    percorso.write_text(MODELLO.replace('__DATI__', js), encoding='utf-8')
    log('scritto %s (%.0f KB)' % (percorso.relative_to(RADICE), percorso.stat().st_size / 1024))

def riquadro_principi():
    """Sezione '## Principi' di CLAUDE.md della radice, in un riquadro in cima alla HOME."""
    s = sezione_md('CLAUDE.md', 'Principi')
    if not s: return ''
    return ('<div style="border:1px solid var(--linea);border-left:5px solid var(--acc);background:var(--pan);border-radius:6px;padding:4px 18px;margin:0 0 16px">'
            '<h2>%s</h2>%s<p class="mut">Dalla sezione Principi di <a href="#_s_claude">CLAUDE.md</a>: si modifica solo lì.</p></div>' % (html.escape(s[0]), md(s[1])))

def home_generale():
    h = [riquadro_principi(),
         '<p>Master plan generale di <b>RUST_PROJECT</b>. A sinistra i progetti, in fondo i <b>SERVIZI</b>. In alto a sinistra la casella di ricerca: scrivi una parte di parola (<code>01</code>, <code>regole</code>, <code>claude</code>) e scegli.</p>',
         '<table><thead><tr><th>Menu</th><th>Descrizione</th></tr></thead><tbody>']
    for i in top_ids:
        h.append('<tr><td><a href="#%s">%s</a></td><td>%s</td></tr>' % (i, i, html.escape(byid[i]['d'])))
    h.append('<tr><td><a href="#_servizi">SERVIZI</a></td><td>TODO, DONE, CLAUDE, NAVIGATORE, README, piano, indici, INDICE PER ARGOMENTO, SQLite, EGUI_CUSTOM, CLIPPY, REGOLE IN BREVE, DOCUMENTAZIONE CODICE RUST, catalogo, riferimenti</td></tr></tbody></table>')
    return '\n'.join(h)

# --- generale
ind_gen = costruisci_indice(top_ids, True)
servizi.append(('_s_rif', 'RIFERIMENTI', 'tabella di riferimento: menu, sottomenu e parole chiave', pagina_riferimenti(ind_gen)))
serv_dati = [{'id': s[0], 't': s[1], 'd': s[2], 'pagina': s[3]} for s in servizi]
scrivi(USCITA, 'MASTER PLAN - RUST_PROJECT', ordine, top_ids + ['_servizi'], home_generale(), ind_gen, serv_dati)

# --- un micro master plan per ogni progetto di primo livello (dentro la sua cartella)
for tid in top_ids:
    if tid == '01_MASTER_PLAN': continue
    sub = []
    def raccogli(i):
        sub.append(byid[i])
        for f in byid[i]['f']: raccogli(f)
    raccogli(tid)
    home = '<p>Micro master plan di <b>%s</b>: %s. Il master plan generale è in <code>01_MASTER_PLAN\\MASTER_PLAN.html</code>.</p>' % (tid, html.escape(byid[tid]['d']))
    scrivi(Path(byid[tid]['p']) / ('MASTER_PLAN_%s.html' % tid), 'MASTER PLAN - ' + tid, sub, [tid], home, costruisci_indice([tid], False), [])

log('avvisi: %d' % AVVISI[0])
log('ESITO: ' + ('OK' if AVVISI[0] == 0 else 'OK CON AVVISI'))
