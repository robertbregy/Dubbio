"""Eseguire dopo build.py. Controlli senza dipendenze di rete."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
import sys, json, re

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from serie import verifica_indirizzi
from rilascio import verifica_uscite, verifica_dist, verifica_impronte
dist = root / 'dist'
eps = json.loads((root / 'puntate.json').read_text(encoding='utf-8'))['puntate']
verifica_indirizzi(eps)
anteprima = '--anteprima' in sys.argv
verifica_uscite(eps, anteprima)
nomi = verifica_dist(dist, eps, anteprima)
if not anteprima:
    verifica_impronte(dist, nomi)
foglio = 'secondo-dubbio-buona-la-prima.html'
for nome in ['index','vignette','secondo-dubbio',foglio[:-5],eps[0]['id'],'corto-'+eps[0]['id']]:
    probe = deepcopy(eps)
    probe[-1]['id'] = nome
    try:
        verifica_indirizzi(probe)
        raise AssertionError('Indirizzo accettato: '+ nome)
    except ValueError:
        pass
probe = deepcopy(eps)
probe[-1]['dubbi'].append(probe[0]['dubbi'][0])
try:
    verifica_indirizzi(probe)
    raise AssertionError('Vignetta duplicata accettata')
except ValueError:
    pass


class Page(HTMLParser):
    def __init__(self, file):
        super().__init__()
        self.file = file
        self.ids = set()
        self.links = []
        self.panels = []
        self.labels = []
        self.acts = []
        self.feed(file.read_text(encoding='utf-8'))
        self.close()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if 'id' in a:
            assert a['id'] not in self.ids, (self.file, a['id'])
            self.ids.add(a['id'])
        for key in ('href','src','poster','data-send','data-film','data-txt'):
            if a.get(key):
                self.links.append(a[key])
        if a.get('srcset'):
            self.links.extend(pair.strip().split()[0] for pair in a['srcset'].split(','))
        if a.get('property') in ('og:image', 'og:url'):
            self.links.append(a['content'])
        if tag == "body": self.story = a.get("data-story")
        if tag == 'img' and a['src'].startswith('media/battuta-'):
            self.panels.append(a['src'].split('?')[0])
        if tag == 'button' and ('share' in a.get('class','').split() or a.get('data-send','').startswith('dubbio-')):
            self.labels.append(a.get('aria-label'))
        if tag=='video' or 'data-film' in a:
            self.acts.append(a)


from functools import lru_cache
@lru_cache(None)
def impronta(file): return sha256(file.read_bytes()).hexdigest()

pages = {file.name:Page(file) for file in dist.glob('*.html')}
n=0
for name,page in pages.items():
    for link in page.links:
        url=urlsplit(link)
        if url.netloc and url.netloc!='robertbregy.github.io': continue
        path=url.path.removeprefix('/Dubbio/') or name
        if url.path=='/Dubbio/': path='index.html'
        dest = dist/path
        assert dest.is_file(), (name,link)
        if url.fragment and path.endswith('.html'):
            assert url.fragment in pages[path].ids, (name,link)
        if re.fullmatch('v=[a-f0-9]{10}',url.query) and dest.suffix!='.html':
            assert impronta(dest).startswith(url.query[2:]), (name,link)
        n+=1
    if page.labels and not name.startswith('dubbio-'):
        assert all(page.labels) and len(set(page.labels))==len(page.labels), name
    lettura = name in ('index.html',*(p['id']+'.html' for p in eps))
    assert page.links.count(foglio) == int(lettura), name
    assert page.links.count('secondo-dubbio.html') == (2 if lettura else int(name == foglio)), name
    if lettura:
        markup = page.file.read_text(encoding='utf8')
        saluto = markup.split('<div class="farewell wrap">',1)[1].split('</div>',1)[0]
        assert 'href="secondo-dubbio.html" rel="nofollow"' in saluto and 'src="gatto.svg"' in saluto.split('</a>',1)[0]
        gatto = markup.split('<article id="dubbio">',1)[1].split('</article>',1)[0]
        assert gatto.count('<a ') == 1 and 'href="secondo-dubbio.html"' in gatto
        ingresso = gatto.split('<a ',1)[1].split('</a>',1)[0]
        assert 'rel="nofollow"' in ingresso and 'aria-label="Dubbio · Sfoglia il taccuino"' in ingresso
        assert 'media/ritratti.webp' in ingresso and ingresso.endswith('>Dubbio')
        assert 'Secondo Elio' not in ingresso
        assert 'secondo-dubbio' not in markup.split('id="voci">',1)[1].split('</nav>',1)[0]
        elio = markup.split('<article id="elio">',1)[1].split('</article>',1)[0]
        assert f'href="{foglio}" rel="nofollow">Secondo Dubbio</a>' in elio
    if name == foglio:
        leaf = page.file.read_text(encoding='utf-8')
        assert 'noindex,nofollow' in leaf and 'og:image' not in leaf
        assert leaf.count('<article>') == 1 and '<h2>Buona la prima</h2>' in leaf
        assert 'Sta tornando.' in leaf and 'Dubbio.pdf' not in leaf
    for action in page.acts:
        src = action.get('data-film',action.get('src','')).split('?')[0]
        ep = next(p for p in eps if p['id']==action.get('data-slug',page.story))
        assert ep['video']==src, (name,src)
        expected = '«'+ep['dopo_corto']+'»' if ep.get('dopo_corto') else None
        assert action.get('data-after')==expected, name

all_panels=[]
for p in reversed(eps):
    page=pages[p['id']+'.html']
    panel_files=[f'media/battuta-{row[2]}.jpg' for row in p.get('dubbi',[])]
    assert page.panels == panel_files
    all_panels.extend(panel_files)
    assert 'vignette.html' in page.links and '#originale' not in page.links
    assert all('riga-'+str(i+1) in page.ids for i,_ in enumerate(p['racconto']))
    assert {'originale','puntate','trascrizione-striscia'}.issubset(page.ids)
    assert page.links.count(foglio)==1
    originale = p['fumetto']
    copia = str(Path(originale).with_suffix('.webp'))
    def versionato(percorso):
        return percorso+'?v='+impronta(dist/percorso)[:10]
    assert page.links.count(versionato(originale)) == 2
    assert page.links.count(versionato(copia)) == 1
    assert page.links.count(versionato('media/ritratti.webp')) == 3
    assert 'data-film=' in page.file.read_text().split('class="story-end"')[1].split('</article>')[0] or not p.get('video')
home = pages['index.html']
assert not {'testo','lettori','striscia','originale'}.intersection(home.ids)
marks = pages[eps[-1]['id']+'.html'].file.read_text().count('data-graffio=')
assert f'data-margini="{marks}"' in home.file.read_text()
assert {'puntate', 'libro', 'chi'}.issubset(home.ids)
for ep in eps:
    for section in ['testo','striscia'] + (['lettori'] if ep.get('lettori') else []):
        assert ep['id']+'.html#'+section in home.links
for page in [home]+[pages[ep['id']+'.html'] for ep in eps]:
    markup = page.file.read_text()
    assert 'Le avventure di Dubbio, pagina iniziale' in markup
    assert 'DISavventure' not in markup and 'class="ink">DIS' not in markup
    assert markup.count('class="ink" aria-hidden="true"') == 2
    assert markup.count('class="hand"') == markup.count('class="insert"') == 2
    nav = markup.split('id="voci">')[1].split('</nav>')[0]
    assert '>Vignette</a>' in nav and '>Racconto</a>' in nav and foglio not in nav
    assert ('>Con i lettori</a>' in nav) == ('#lettori' in nav)
    assert 'href=""' not in markup
    assert ('id="cerca-puntata"' in markup) == (len(eps) >= 6)
    assert ('class="past-issues"' in markup) == (len(eps) > 3)
assert pages['index.html'].panels == all_panels[:3]
assert Counter(pages['vignette.html'].panels)==Counter(all_panels)
print(f'OK · {len(pages)} pagine, {n} destinazioni, {len(all_panels)} vignette, integrità degli indirizzi e note dopo i titoli.')

# Una descrizione per destinazione. Il taccuino resta escluso.
from html import unescape
titoli, descrizioni, canonici = set(), set(), set()
for name, page in pages.items():
    markup = page.file.read_text(encoding='utf8')
    if name in (foglio, 'secondo-dubbio.html'):
        assert 'noindex,nofollow' in markup and 'og:image' not in markup
        continue
    for pattern, valori in ((r'<title>(.*?)</title>', titoli),
                             (r'<meta name="description" content="([^"]+)">', descrizioni)):
        unici = [unescape(v).strip() for v in re.findall(pattern, markup)]
        assert len(unici) == 1 and unici[0] and unici[0] not in valori, (name, unici)
        valori.add(unici[0])
    if anteprima:
        assert 'noindex,nofollow' in markup and 'og:url' not in markup and 'rel="canonical"' not in markup, name
    else:
        assert 'noindex' not in markup and 'data-anteprima' not in markup
        canonical = re.findall(r'<link rel="canonical" href="([^"]+)">',markup)
        assert len(canonical) == 1 and canonical[0] not in canonici, name
        canonici.add(canonical[0])
        assert 'og:image:alt' in markup and 'twitter:card' in markup
print(f'OK · {len(titoli)} titoli e descrizioni distinti, anteprima={anteprima}')
