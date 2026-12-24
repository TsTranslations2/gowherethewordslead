# Build the static site from T's Word files.  python3 -I site.py <docs dir> <out dir>
import sys, os, re, json, html, zipfile, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import docx
from parse import runs_of, glyphs

DOCS, OUT = sys.argv[1], sys.argv[2]
FONT = '/mnt/project-files/fonts/Semitic Early Canva.ttf'
GEN = os.path.dirname(os.path.abspath(__file__))
esc = html.escape

def load(fn):
    d = docx.Document(fn)
    ps = d.paragraphs
    start = next(i for i, p in enumerate(ps) if re.match(r'Mizmowr / Psalms \d+', p.text.strip()))
    items, yt = [], None
    for p in ps[start+1:]:
        txt = p.text
        if not txt.strip(): continue
        if txt.startswith('Listen to this'):
            m = re.search(r'https://youtu\S+', txt)
            if m: yt = m.group(0)
            break
        rs = runs_of(p)
        m = re.match(r'(\d+)\t', txt)
        if m:
            s = len(m.group(0))
            while s and rs:
                if len(rs[0][1]) <= s: s -= len(rs[0][1]); rs.pop(0)
                else: rs[0][1] = rs[0][1][s:]; s = 0
            # a note typed on a new line inside the verse's paragraph becomes its own note box
            notes = []
            for i, (k, t) in enumerate(rs):
                j = t.find('\nTranslator note')
                if j >= 0:
                    notes = [r[:] for r in [[k, t[j + len('\nTranslator note'):]]] + rs[i+1:]]
                    while notes and not notes[0][1].lstrip(': '): notes.pop(0)  # colon may be its own run
                    if notes: notes[0][1] = notes[0][1].lstrip(': ')
                    rs = rs[:i] + ([[k, t[:j]]] if t[:j] else [])
                    break
            items.append(('v', int(m.group(1)), rs))
            if notes: items.append(('n', None, notes))
        elif txt.startswith('Translator note'):
            t = rs[0][1].replace('Translator note:', '', 1).lstrip()
            rs[0][1] = t
            if not t: rs.pop(0)
            items.append(('n', None, rs))
        else:
            items.append(('o', None, rs))
    if not yt:
        rels = zipfile.ZipFile(fn).read('word/_rels/document.xml.rels').decode()
        y = re.findall(r'Target="(https://(?:www\.)?youtu[^"]+)"', rels)
        yt = y[-1] if y else None
    return items, yt

G = None
def pw(word, cls='pw'):
    x, uses = 0, []
    for c in word:
        g = G['g'].get(c)
        if not g: x += G['upm']*0.3; continue
        uses.append(f'<use href="#g-{c}" x="{x}"/>'); x += g['w']
    h = G['asc'] - G['desc']
    return f'<svg class="{cls}" viewBox="0 {-G["asc"]} {x} {h}" role="img" aria-label="picto"><title>{esc(word)}</title>{"".join(uses)}</svg>'

def sprite():
    return '<svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs>' + ''.join(
        f'<path id="g-{c}" d="{g["d"]}"/>' for c, g in G['g'].items()) + '</defs></svg>'

def render_runs(rs):
    out = []
    for k, t in rs:
        if k == 'p':
            out.append(''.join(pw(s) if s.strip() else s for s in re.split(r'(\s+)', t)))
        else:
            out.append(f'<span class="{k}">{esc(t)}</span>')
    return ''.join(out)

def render_items(items):
    out = []
    for kind, n, rs in items:
        if kind == 'v':
            out.append(f'<li id="v{n}"><a class="n" href="#v{n}">{n}</a><div>{render_runs(rs)}</div></li>')
        elif kind == 'n':
            out.append(f'<li class="note"><span></span><div><b>Translator note:</b> {render_runs(rs)}</div></li>')
        else:
            out.append(f'<li><span></span><div>{render_runs(rs)}</div></li>')
    return '\n'.join(out)

import hashlib
BOOKS = [l.split('|') for l in open(os.path.join(GEN, 'books.txt')).read().strip().split('\n')]
LIVE = {'Mizmowr': 'mizmowr'}  # Hebrew name -> folder, for books on the site

def menu(root):
    live = ''.join(f'<a href="{root}{LIVE[h]}/index.html">{esc(h)} <i>({esc(e)})</i></a>' for h, e in BOOKS if h in LIVE)
    return f'<details class="dd"><summary>Sephariym</summary><div class="menu">{live}<a class="all" href="{root}index.html#books">All 39 Sephariym →</a></div></details>'
VER = hashlib.md5((open(os.path.join(GEN, 'style.css')).read() + open(os.path.join(GEN, 'app.js')).read()).encode()).hexdigest()[:8]

def page(title, desc, body, depth):
    t = open(os.path.join(GEN, 'page.html')).read()
    root = '../' * depth
    return (t.replace('{{TITLE}}', esc(title)).replace('{{DESC}}', esc(desc))
             .replace('{{MENU}}', menu(root)).replace('{{ROOT}}', root).replace('{{SPRITE}}', sprite()).replace('{{BODY}}', body).replace('{{V}}', VER))

chapters = sorted({int(m.group(1)) for f in os.listdir(DOCS) for m in [re.match(r'Miz (\d+) - full picto\.docx$', f)] if m})
data = {}
chars = set('rfmzm')
for n in chapters:
    full, yt = load(f'{DOCS}/Miz {n} - full picto.docx')
    tl, yt2 = load(f'{DOCS}/Miz {n} - translit only.docx')
    data[n] = (full, tl, yt or yt2)
    for _, _, rs in full:
        for k, t in rs:
            if k == 'p': chars |= set(t.replace(' ', ''))
G = glyphs(FONT, chars)

os.makedirs(OUT, exist_ok=True)
shutil.copy(os.path.join(GEN, 'style.css'), os.path.join(OUT, 'style.css'))
shutil.copy(os.path.join(GEN, 'app.js'), os.path.join(OUT, 'app.js'))
for f in ('favicon.svg', 'favicon.png', 'apple-touch-icon.png', 'share.png'): shutil.copy(os.path.join(GEN, f), os.path.join(OUT, f))
pdfs = {}
for n in chapters:
    full, tl, yt = data[n]
    d = os.path.join(OUT, 'mizmowr', str(n)); os.makedirs(d, exist_ok=True)
    prev = f'<a href="../{n-1}/index.html">← Mizmowr {n-1}</a>' if n-1 in data else '<span></span>'
    nxt = f'<a href="../{n+1}/index.html">Mizmowr {n+1} →</a>' if n+1 in data else '<span></span>'
    links = []
    if yt: links.append(f'<a class="yt" href="{esc(yt)}" target="_blank" rel="noopener">▶ Listen to the read-along</a>')
    body = f'''<section class="band ch"><div class="wrap">
 <div class="head">
  <div><a class="crumb" href="../index.html#chapters">← All Mizmowr chapters</a><h1>Mizmowr <span class="en">(Psalm)</span> {n}</h1><small>Translated by T Haston</small></div>
  <div class="seg" role="group" aria-label="Version"><button data-mode="full" aria-pressed="true">Full picto</button><button data-mode="tl" aria-pressed="false">Translit only</button></div>
  <div class="act">{''.join(links)}</div>
 </div>
 <div class="body">
  <div><ol class="full">{render_items(full)}</ol><ol class="tl">{render_items(tl)}</ol>
  <nav class="pn">{prev}<a href="../index.html#chapters">All chapters</a>{nxt}</nav></div>
  <aside><div class="key">
   <div><h4>Bold</h4>The English translation, in Hebrew word order.</div>
   <div><h4><i>Italic</i></h4>The transliteration: the Hebrew word spelled out letter for letter in English letters.</div>
   <div class="kp"><h4>Gold letters</h4>The word in the early Hebrew picto letters, read right to left, followed by what the letters picture in this verse. <a href="../../chart/index.html">See the picto chart</a>.</div>
   <div><h4>Translator note</h4>Comments sit after the verse they belong to.</div>
  </div></aside>
 </div>
</div></section>'''
    open(os.path.join(d, 'index.html'), 'w').write(page(f'Mizmowr (Psalm) {n}', f'Mizmowr (Psalm) {n} translated from the Hebrew by T Haston, word by word with transliteration and picto meanings.', body, 2))

grid = ''.join(f'<a href="{n}/index.html">{n}</a>' if n in data else f'<span>{n}</span>' for n in range(1, 151))
bk = open(os.path.join(GEN, 'book.html')).read().replace('{{MARK}}', pw('rfmzm', 'big')).replace('{{GRID}}', grid).replace('{{COUNT}}', str(len(chapters)))
open(os.path.join(OUT, 'mizmowr', 'index.html'), 'w').write(page('Mizmowr (Psalms)', 'Mizmowr (Psalms) translated from the Hebrew by T Haston: full picto and translit-only versions of each chapter, with read-along videos.', bk, 1))
cards = []
for i, (heb, en) in enumerate(BOOKS, 1):
    if heb == 'Mizmowr':
        cards.append(f'<a class="bk on" href="mizmowr/index.html"><b>{esc(heb)}</b><i>({esc(en)})</i><em>{len(chapters)} of 150 chapters</em></a>')
    else:
        cards.append(f'<span class="bk"><b>{esc(heb)}</b><i>({esc(en)})</i><em>Coming</em></span>')
idx = open(os.path.join(GEN, 'home.html')).read().replace('{{MARK}}', pw('myrpx', 'big')).replace('{{BOOKS}}', ''.join(cards))
open(os.path.join(OUT, 'index.html'), 'w').write(page("T Haston Translations: Go Where the Words Lead", 'The Hebrew Sephariym translated by T Haston, word by word in Hebrew order, with full picto and translit-only versions.', idx, 0))
ab = open(os.path.join(GEN, 'about.html')).read()
os.makedirs(os.path.join(OUT, 'about'), exist_ok=True)
open(os.path.join(OUT, 'about', 'index.html'), 'w').write(page("About · T Haston Translations", 'How T Haston translates the Hebrew Sephariym and how to read the full picto and translit-only versions.', ab, 1))
rows = [l.split('\t') for l in open(os.path.join(GEN, 'chart.tsv')).read().strip().split('\n')]
tr = ''.join(f'<tr><td>{pw(k, "cg")}</td><td class="hb" lang="he">{h}</td><td class="nm">{esc(nm)}</td><td>{esc(m)}</td></tr>' for k, h, nm, m in rows)
ch = f'''<header class="band hero slim"><div class="wrap"><div><h1>Picto chart</h1><p class="meaning">The early Hebrew letters and what each one pictures.</p></div></div></header>
<section class="band about chart"><div class="wrap">
 <p>Each Hebrew letter began as a picture. In the full picto version, every word is shown in these early letters, read right to left, followed by what its letters picture in that verse. The meaning chosen for each letter depends on what the verse is saying.</p>
 <table><thead><tr><th>Picto</th><th>Hebrew</th><th>Letter</th><th>What it pictures</th></tr></thead><tbody>{tr}</tbody></table>
</div></section>'''
os.makedirs(os.path.join(OUT, 'chart'), exist_ok=True)
open(os.path.join(OUT, 'chart', 'index.html'), 'w').write(page("Picto chart · T Haston Translations", 'The early Hebrew picto letters and what each one pictures, as used in T Haston\'s full picto translations.', ch, 1))
print('built', len(chapters), 'chapters', sorted(chars))
