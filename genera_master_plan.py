# -*- coding: utf-8 -*-
"""Genera il master plan di RUST_PROJECT.

Uso:  python 01_MASTER_PLAN\\genera_master_plan.py
Produce, da una sola lettura del disco:
  - 01_MASTER_PLAN\\MASTER_PLAN.html        il master plan GENERALE: un solo file HTML con tutti i progetti e i SERVIZI;
  - <NN_PROGETTO>\\MASTER_PLAN_<NN_PROGETTO>.html   il micro master plan di ogni progetto (es. 04_CASA\\MASTER_PLAN_04_CASA.html),
    con i soli menu di quel progetto e dei suoi micro.
Fonti (lette, mai modificate): 03_CODICI\\CODICI.csv, CLAUDE.md / TODO.md / DONE.md / README_*.MD / CODICI_*.MD di ogni livello,
97_REGOLE\\*.md, PIANO_PROGETTO_RUST.md, README_RUST_PROJECT.MD, 01_MASTER_PLAN\\parole_chiave.csv (parole chiave scelte a mano).
Non entrano mai: BAT, LOG, SALVATAGGI, ACCESS e il README personale. 98_TARGET entra come nodo di sola spiegazione (scheda RUOLO da 97_REGOLE\PROCESSO.md).
I file generati NON si modificano a mano e NON vanno su git. Link diretto a una pagina:  MASTER_PLAN.html#04_CASA/04_AUTO@TODO
Log: LOG\\MASTER_PLAN\\MP_<data_ora>_LOG.txt. Uscita: 0 OK, 2 errore.
"""
import csv, datetime, html, json, re, sys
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
            chiudi_liste(); l = len(m.group(1)); out.append('<h%d>%s</h%d>' % (l, inline(m.group(2)), l)); i += 1; continue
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
        aggiungi('CLAUDE', dirp / 'CLAUDE.md'); aggiungi('TODO', dirp / 'TODO.md'); aggiungi('DONE', dirp / 'DONE.md')
        for f in sorted(dirp.glob('README_*.MD')) + sorted(dirp.glob('README_*.md')): aggiungi('README', f)
        for f in sorted(dirp.glob('CODICI_*.MD')): aggiungi('CODICI', f)
    return docs

def sottocartelle(dirp, rel):
    if rel == '':
        return sorted(d for d in dirp.iterdir() if d.is_dir() and re.match(r'^\d\d_', d.name) and d.name not in ESCLUSE_TOP and d.name not in NASCOSTE)
    if re.match(r'^\d\d_', rel.split('/')[0]):
        return sorted(d for d in dirp.iterdir() if d.is_dir() and re.match(r'^\d\d_[A-Z0-9]{4}$', d.name) and d.name not in NASCOSTE)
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
    h = ['<p>Attività in corso e prossimo passo di ogni livello (da <code>TODO.md</code>).</p>',
         '<table><thead><tr><th>Livello</th><th>Attive</th><th>Prossimo da fare</th></tr></thead><tbody>']
    elenco = [('_s_todo', 'RUST_PROJECT (generale)', RADICE)] + [(n['id'] + '@TODO', n['t'], Path(n['p'])) for n in ordine]
    for rif, titolo, d in elenco:
        f = d / 'TODO.md'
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
    h = ['<p>Ultime voci di <code>DONE.md</code> di ogni livello.</p>']
    elenco = [('_s_done', 'RUST_PROJECT (generale)', RADICE)] + [(n['id'] + '@DONE', n['t'], Path(n['p'])) for n in ordine]
    for rif, titolo, d in elenco:
        f = d / 'DONE.md'
        if not f.exists(): continue
        voci = [x for x in leggi(f).split('\n') if x.startswith('## ') or re.match(r'^- \d{4}-', x)][:6]
        if voci:
            h.append('<h3><a href="#%s">%s</a></h3><ul>%s</ul>' % (rif, html.escape(titolo), ''.join('<li>%s</li>' % inline(re.sub(r'^(## |- )', '', v)) for v in voci)))
    return '\n'.join(h)

def pannello_catalogo():
    h = ['<p>Fonte: <code>03_CODICI\\CODICI.csv</code>. Identità = (livello, codice).</p><table><thead><tr><th>Codice</th><th>Liv.</th><th>Padre</th><th>Nome</th><th>Cartella</th><th>Crate</th><th>Repository GitHub</th><th>Stato</th></tr></thead><tbody>']
    for r in righe_cat:
        cid = r['Cartella'].replace('\\', '/')
        link = ('<a href="#%s">%s</a>' % (cid, r['Codice'])) if cid in byid else r['Codice'] + ' <span class="mut">(cartella da creare)</span>'
        h.append('<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td><code>%s</code></td><td><code>%s</code></td><td><code>RUST_%s_%s</code></td><td>%s</td></tr>' % (
            link, r['Livello'], r['IdPadre'] or '-', html.escape(r['NomeEsteso']), html.escape(r['Cartella']), r['Crate'], r['Livello'], r['Codice'], r['Stato']))
    return '\n'.join(h + ['</tbody></table>'])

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
        righe.append(('RUST_%s_%s' % (r['Livello'], r['Codice']), 'macro' if not r['IdPadre'] else 'micro', r['Cartella'].replace('\\', '/'), r['Cartella'].replace('\\', '/')))
    t = ['<p>Una repository per ogni macro e micro, piu\' la radice e i servizi. Tutte si chiamano <code>RUST_...</code> (regola del prefisso). Lo stato qui sotto e\' letto dal disco quando si genera il master plan (<code>.git</code> presente, <code>origin</code> impostato), non dice se il push e\' stato fatto.</p>',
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
                (r'-ge 4', 'solo nei macro 04-09 e nel livello 96')]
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
        for n in set(re.findall(r'\b((?:Az|Menu)-[A-Za-z]+)\b', codice)):
            if n in corpi and n not in visti and n not in GENERICHE:
                visti.add(n)
                sub = analizza(corpi[n], visti)
                aggiungi('file', sub['file']); aggiungi('prog', sub['prog']); aggiungi('log', sub['log'])
                r['si'] = r['si'] or sub['si']   # True batte 'cond'
        return r
    def leggi_voci(a, b):
        out, blocco = [], ''
        for r in righe[a:b]:
            if re.match(r'^\s{8}if \((.+)\) \{\s*$', r): blocco = cond_it(re.match(r'^\s{8}if \((.+)\) \{\s*$', r).group(1)); continue
            if re.match(r'^\s{8}\}\s*$', r): blocco = ''; continue
            m = voce_re.search(r)
            if not m: continue
            ci = re.match(r'^\s*if \((.*)\) \{ \$v\.Add', r)
            txt = pulisci(m.group(2) if m.group(2) is not None else m.group(3))
            an = analizza(r)
            if an['si'] == 'cond': an['si'] = bool(re.search(r'chiede SI', txt, re.I))
            out.append((m.group(1), txt, cond_it(ci.group(1)) if ci else blocco, an))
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
    for r in righe[a:b]:
        m = re.search(r"\(Macro '([^']+)' '([^']*)'", r) or re.search(r"Chiave = '([A-Z])'; Testo = '([^']*)'", r)
        if m: principale.append((m.group(1), pulisci(m.group(2)), ''))
    rapide = leggi_voci(a, b)   # azioni a una lettera nel menu principale (Voce ... in Voci-Radice)
    # ---- sottomenu: un blocco  'X' { ... }  per ogni lettera in Voci-Macro
    a = idx(r'^function Voci-Macro'); b = idx(r'^\}', a)
    sotto, corr = {}, None
    for n in range(a, b):
        mc = re.match(r"^\s{8}'([A-Z])' \{\s*$", righe[n])
        if mc: corr = mc.group(1); ini = n + 1; continue
        if corr and re.match(r'^\s{8}\}\s*$', righe[n]): sotto[corr] = leggi_voci(ini, n); corr = None
    # ---- menu dentro una cartella
    ini = idx(r"Sep 'AZIONI SU QUESTA"); fin = idx(r"Sep 'CARTELLE CONTENUTE", ini)
    cartella = leggi_voci(ini, fin)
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

    h = ['<p>Specifiche d\'uso dei menu del navigatore (<code>BAT\\NAVIGATORE.bat</code>; per aprire questo master plan: menu <b>M</b>, voce <b>1</b>). '
         '<b>Pagina generata</b> da <code>BAT\\NAVIGATORE.ps1</code> e dalla cartella <code>BAT</code>: una voce nuova nello script compare qui alla rigenerazione (la voce <b>M</b> del navigatore rigenera da sola quando lo script è più recente).</p>',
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
    h.append('<h2>Raccordo voce → file bat / script</h2><p class="mut">Per ogni voce i file richiamati (direttamente o tramite le funzioni <code>Az-*</code> e <code>Menu-*</code> dello script), i programmi, se prevede la conferma <b>SI</b> e dove scrive il log. Ogni voce scrive anche una riga in <code>LOG\\NAVIGATORE_LOG.txt</code>.</p>')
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
    usati = {x.split('\\')[-1] for x in per_file} | {'NAVIGATORE.ps1', 'NAVIGATORE_RUST_PROJECT.bat'}
    liberi = [n for n in presenti if n not in usati]
    h.append('<p class="mut">Ingresso: <code>BAT\\NAVIGATORE_RUST_PROJECT.bat</code> avvia <code>BAT\\NAVIGATORE.ps1</code>. File di <code>BAT</code> che il navigatore <b>non richiama</b> (servizi indiretti, bat originali o ancora da collegare): %s.</p>' % (
        ', '.join('<code>%s</code>' % html.escape(n) for n in liberi) or 'nessuno'))
    h.append('<p class="mut">Gli stessi tasti hanno significati diversi nei diversi menu (per esempio <code>M</code>, <code>S</code>, <code>D</code>, <code>R</code>): vale la tabella del menu in cui ci si trova.</p>')
    return '\n'.join(h)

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

def home_generale():
    h = ['<p>Master plan generale di <b>RUST_PROJECT</b>. A sinistra i progetti, in fondo i <b>SERVIZI</b>. In alto a sinistra la casella di ricerca: scrivi una parte di parola (<code>01</code>, <code>regole</code>, <code>claude</code>) e scegli.</p>',
         '<table><thead><tr><th>Menu</th><th>Descrizione</th></tr></thead><tbody>']
    for i in top_ids:
        h.append('<tr><td><a href="#%s">%s</a></td><td>%s</td></tr>' % (i, i, html.escape(byid[i]['d'])))
    h.append('<tr><td><a href="#_servizi">SERVIZI</a></td><td>TODO, DONE, CLAUDE, NAVIGATORE, README, piano, indici, catalogo, riferimenti</td></tr></tbody></table>')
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
