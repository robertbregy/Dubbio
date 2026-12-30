"""Genera il sito e il PDF dalla stessa raccolta, in ordine cronologico."""
from pathlib import Path
from html import escape as e
import json, re, sys, subprocess, math

root = Path(__file__).resolve().parent
dist = root/'dist'
data = json.loads((root/'puntate.json').read_text(encoding='utf8'))
eps = data['puntate']
assert len(set(p['id'] for p in eps)) == len(eps)
for p in eps:
    assert re.fullmatch(r'[a-z0-9-]+',p['id']) and p['id'] != "index" and p['link'].startswith('https://')
    for k in ('illustrazione','fumetto','video','trascrizione','manifesto'):
        if p.get(k) and not (dist/p[k]).is_file():
            raise FileNotFoundError(p[k])

def preview(p, side):
    prefix = '' if p['id']=='natale' else p['id']+'-'
    return f'media/{prefix}{side}'

if '--solo-web' not in sys.argv:
    subprocess.run([sys.executable,str(root/'libro.py'),str(root)],check=True)
    for n,p in enumerate(eps,1):
        for side,page in [('sinistra',n*2),('destra',n*2+1)]:
            subprocess.run(['pdftoppm','-f',str(page),'-l',str(page),'-singlefile','-scale-to','1050','-jpeg','-jpegopt','quality=89',str(dist/'Dubbio.pdf'),str(dist/preview(p,side))],check=True)

icons={
    'leggi':'<path d="M12 6C9 3.8 5.5 3.6 1.8 4.6v14.1c3.8-1 7.2-.7 10.2 1.3 3-2 6.4-2.3 10.2-1.3V4.6C18.5 3.6 15 3.8 12 6v14"/>',
    'play':'<path stroke="none" fill="currentColor" d="M5 4Q5 1 7.6 2.7L21 10.6Q23 12 21 13.4L7.6 21.3Q5 23 5 20Z"/>',
    'pausa':'<path stroke-width="5" d="M7 5v14M17 5v14"/>',
    'menu':'<path d="M2 6h20M2 12h20M2 18h20"/>',
    'chiudi':'<path d="M5 5l14 14M19 5 5 19"/>',
    'zampa':'<g stroke="none" fill="currentColor" transform="rotate(-16 12 12)"><ellipse cx="4" cy="9" rx="2.4" ry="3.6" transform="rotate(-24 4 9)"/><ellipse cx="9" cy="5.3" rx="2.4" ry="3.5"/><ellipse cx="15.2" cy="5" rx="2.4" ry="3.6"/><ellipse cx="20" cy="9" rx="2.4" ry="3.6" transform="rotate(24 20 9)"/><path d="M5 16Q12 4 19 16C23 23 17 23 14 22Q12 21 10 22C6 23 1 22 5 16"/></g>',
    'pdf':'<path d="M5 2h10l4 4v16H5zM14 2v6h5M8 13h8M8 17h5"/>',
    'condividi':'<circle cx="6" cy="12" r="3"/><circle cx="18" cy="5" r="3"/><circle cx="18" cy="19" r="3"/><path d="m9 10 6-3M9 14l6 3"/>',
    'zoom':'<circle cx="10" cy="10" r="7"/><path d="M7 10h6m-3 3V7m5 8 6 6"/>',
    'foto':'<rect x="3" y="3" width="18" height="18" rx="3"/><circle cx="8.5" cy="8.5" r="1.5"/><path d="m4 19 5-5 3 3 5-6 4 5"/>',
    'striscia':'<path d="M4 3h16a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2h-8l-7 5 1-5H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2Z"/><path stroke-width="2.5" d="M8 10h.1m4 0h.1m4 0h.1"/>'
}
def icon(name):
    return f'<svg aria-hidden="true" viewBox="0 0 24 24" class="icon {name}" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round">{icons[name]}</svg>'
def label(p):
    n=p['numero']
    return 'Capitolo '+{0:'zero',1:'uno'}.get(n,str(n))
def text(t):
    return e(t[:-1])+'<span class="red">'+t[-1]+'</span>' if t.endswith(('?','.')) else e(t)
def external(url,name):
    return f'<a class="line" rel="noopener noreferrer" target="_blank" href="{e(url)}">{name}</a>'
def film(p,style='hot'):
    if not p.get('video'): return ''
    return f'''<a class="btn {style}" data-film href="{e(p["video"])}" data-txt="{e(p.get("trascrizione",""))}" data-title="{title(p)}">{icon('play')}Guarda il corto <span>{e(p["durata"])}</span></a>'''
def title(p):
    return e(' '.join(p['apertura'].split()))

def thumb(p):
    return f'<img width="1402" height="1122" loading="lazy" src="{e(p["illustrazione"])}" alt="">'

def card(p,current):
    url=p['id']+'.html#testo'
    mark=' · <strong>Sei qui</strong>' if current else ''
    active=' aria-current="page"' if current else ''
    return f'''<li class="episode">{thumb(p)}
    <div><span>{label(p)} · {e(p['data'])}{mark}</span>
    <h3><a href="{url}" data-id="{p['id']}"{active}>{title(p)}</a></h3>
    <a href="{url}" class="line">Leggi il capitolo</a> {external(p['link'],'Post su LinkedIn')}</div>
    {film(p,'outline')}</li>'''

def adjacent(i,step):
    if not 0 <= i+step < len(eps):
        return ''
    other=eps[i+step]
    direction="← Precedente" if step<0 else "Successivo →"
    return f'<a class="turn" href="{other["id"]}.html#testo">{thumb(other)}<span>{direction}<b>{title(other)}</b></span></a>'

def build(p):
    logo='<a class="logo" href="index.html" aria-label="Le avventure di Dubbio, pagina iniziale"><img src="gatto.svg" width="54" height="47" alt=""><span><small>Le avventure di</small> Dubbio<span class="red">.</span></span></a>'
    opening=text(p['apertura']).replace('\n','<br>')
    reader=''.join(f'<details><summary>{e(q)}</summary><p>{e(a)}</p></details>' for q,a in p['lettori'])
    author=e(data['autore'])
    question=e(p['domanda'])
    story=[]
    for i,t in enumerate(p['testo']):
        if t==p['domanda']:
            story.append(f'<div class="pull"><blockquote>{text(t)}</blockquote><button class="link share">{icon("condividi")}Condividi la domanda</button></div>')
        else: story.append('<p>'+e(t)+'</p>')
        if i==2 and p.get('manifesto'):
            story.append(f'<a class="link" data-image href="{e(p["manifesto"])}" data-info="{e(p.get("didascalia",p["tema"]))}">{icon("foto")}{e(p.get("pulsante","Guarda la copertina"))}</a>')
    left=''.join(story)
    minutes=math.ceil(len(' '.join(p.get('racconto') or p['testo']).split())/200)
    extra=''.join(card(other,other is p) for other in eps)
    pos=eps.index(p)
    start=f'<span>È la prima volta che incontri Dubbio? </span><a class="line" href="{eps[0]["id"]}.html#testo">Comincia dall’inizio →</a>' if pos else ''
    teaser='<p class="soon">Nella prossima avventura<br><b>A che età?</b></p>' if p['id']=='verifica-eta' and p is eps[-1] else ''
    page=2*(eps.index(p)+1)
    pub=e(p['data'])
    chapter=''.join(f'<p id="riga-{n}">{e(t)}</p>' for n,t in enumerate(p.get('racconto',[]),1))
    if chapter:
        chapter=f'<div class="copy chapter">{chapter}</div>'
        selection=f'<div class="choice"><a href="#originale" class="line" data-post>Dal post su LinkedIn</a><a href="#striscia" class="line">La striscia</a></div>'
        left=f'<details id="originale"><summary>Dal post su LinkedIn</summary><div class="meta">Rielaborazione del post del {pub}</div><h3>{e(p["titolo"])}</h3><div class="copy">{left}</div></details>'
    else:
        selection=''
        left=f'<div class="copy">{left}</div>'
    book=dist/'Dubbio.pdf'
    size= (f' · {book.stat().st_size/1000000:.1f} MB'.replace('.',',')) if book.exists() else ''
    return f'''<!doctype html>
<html lang="it"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Le avventure di Dubbio · {e(p["apertura"].replace(chr(10)," "))} | {author}</title>
<meta name="description" content="{e(data["sottotitolo"])} {question} Una rubrica di {author}.">
<meta name="author" content="{author}"><meta name="theme-color" content="#fcfbf8">
<link rel="icon" type="image/svg+xml" href="gatto.svg"><link rel="preload" href="font/fraunces/Fraunces_700Bold.ttf" as="font" type="font/ttf" crossorigin>
<link rel="stylesheet" href="stile.css?v=4"><script defer src="lettura.js?v=3"></script></head>
<body id="inizio" data-story="{p['id']}"><a class="skip" href="#testo">Vai al testo</a>
<header><div class="wrap head">{logo}
<nav aria-label="Sezioni" id="voci"><a href="#testo">Il racconto</a><a href="#puntate">Capitoli</a><a href="#lettori">I vostri dubbi</a><a href="#chi">Chi è Dubbio?</a><a href="#libro">Il libro</a></nav>
<a class="mobile-index" href="#puntate">Capitoli</a><a href="#libro" class="btn outline">{icon("leggi")}Il libro</a>
<button id="toggle" aria-expanded="false" aria-controls="voci" aria-label="Menu">{icon("menu")}{icon("chiudi")}</button></div>
<div class="wrap intro"><p>Un gatto nero, un umano e qualche dubbio sulla nostra vita digitale.</p><nav aria-label="Discussione">{external(p['link'],'Discutiamone su LinkedIn')}</nav></div></header>
<main>
<section class="wrap hero" aria-labelledby="titolo">
<div class="eyebrow">{icon("zampa")}{label(p)} <i aria-hidden="true">/</i> <span>{e(p.get("etichetta",p["tema"]))}</span></div>
<h1 id="titolo" class="{'long' if len(p['apertura'])>19 else 'short'}">{opening}</h1>
<img class="cover" fetchpriority="high" width="1402" height="1122" src="{e(p["illustrazione"])}" alt="{e(p["alt"])}">
<p class="deck">{question}</p>
<div class="actions"><a class="btn hot" href="#testo">{icon("leggi")}Leggi il capitolo</a>{film(p,'read')}</div>
<div class="first">{start}<a id="resume" hidden class="line"></a></div>
</section>
<section id="testo" class="wrap story">
<article>
<div class="meta"><b>{author}</b> <span>{pub}</span><span>{minutes} min di lettura</span></div>
<h2>{text(' '.join(p['apertura'].split()))}</h2>
<p class="subtitle">{e(p["capitolo"])}</p>
{selection}{chapter}{left}
{external(p['link'],'Apri l’originale su LinkedIn')}</article>
<aside id="striscia">
<div class="comic-head"><h3>{icon("striscia")}La striscia</h3><a href="{e(p["fumetto"])}" data-image data-info="La striscia di Dubbio" class="link">{icon("zoom")}Ingrandisci</a></div>
<a href="{e(p["fumetto"])}" data-image data-info="La striscia di Dubbio" class="art"><img loading="lazy" src="{e(p["fumetto"])}" width="1024" height="1536" alt="{e(p["descrizione"])}"></a>
<details class="script"><summary>Leggi la striscia in testo</summary><p>{e(p["descrizione"])}</p></details>
</aside>
</section>
<nav class="wrap turns" aria-label="Sfoglia i capitoli">{adjacent(pos,-1)}<a href="#puntate" class="line">Tutti i capitoli</a>{adjacent(pos,1)}{teaser}</nav>
<section class="wrap archive" id="puntate"><h2>Capitoli<span class="red">.</span></h2>
<ul>{extra}</ul></section>
<section class="wrap duo reader" id="lettori">
<div><h2>I vostri dubbi<span class="red">.</span></h2><p>Dal dialogo su LinkedIn, in sintesi.</p>
{external(p['link'],'Partecipa alla conversazione')}</div><div class="list">{reader}</div></section>
<section class="dark" id="libro"><div class="wrap duo">
<div><div class="eyebrow">{icon("leggi")}Il libro</div><h2>Le avventure di Dubbio<span class="red">.</span></h2>
<p>Un capitolo, due pagine. A sinistra il racconto, a destra la striscia. Ogni volta che torno a scrivere, il gatto si prende un’altra pagina.</p>
<div class="actions"><a href="Dubbio.pdf" class="btn light" download="Dubbio.pdf">{icon("pdf")}Scarica il PDF</a>
<a class="line" href="Dubbio.pdf" target="_blank" rel="noopener">Sfoglia il libro</a></div>
<p class="fine">Edizione del {e(data["edizione"])}{size}</p></div>
<a class="spread" href="Dubbio.pdf#page={page}" target="_blank" rel="noopener" aria-label="Apri il {label(p).lower()} nel PDF">
<img width="687" height="1050" loading="lazy" src="{preview(p,'sinistra')}.jpg" alt=""><img width="687" height="1050" loading="lazy" src="{preview(p,'destra')}.jpg" alt=""></a>
</div></section>
<section id="chi" class="wrap duo who">
<img width="1122" height="1402" loading="lazy" src="media/invio.webp" alt="Dubbio con una zampa sul tasto Invio. Sullo sfondo, il lago di Lugano.">
<div><div class="eyebrow">{icon('zampa')}Chi è Dubbio?</div><h2>Il gatto nero che ti attraversa lo schermo<span class="red">.</span></h2>
<p>Il gatto nero del post di Natale ha deciso di restare.</p>
<p>Si è sistemato sulla mia scrivania e ha preso la fastidiosa abitudine di mettersi tra me e lo schermo, con una zampa sul tasto Invio, ogni volta che ritiene che io stia per fare una stupidaggine.</p>
<p>Devo ammettere che interviene più spesso di quanto avrei immaginato.</p>
<p>L’ho chiamato Dubbio.</p>
{external('https://www.linkedin.com/posts/robert-bregy-174652181_il-gatto-nero-del-post-di-natale-ha-deciso-share-7543337613898870785-AVwE','Leggi la presentazione su LinkedIn')}
</div></section>
</main>
<footer class="wrap">{logo}<span>Una rubrica di {author}</span><a href="#inizio">Torna in alto</a></footer>
<dialog aria-label="Galleria" id="viewer"><div class="bar"><b></b><button aria-label="Chiudi">{icon('chiudi')}</button></div><div class="content"></div><a class="transcript" hidden target="_blank" rel="noopener">Trascrizione del corto</a></dialog>
<span id="notice" role="status"></span></body></html>'''

for p in eps:
    (dist/(p['id']+'.html')).write_text(build(p),encoding='utf8')
(dist/'index.html').write_bytes((dist/(eps[-1]['id']+'.html')).read_bytes())
(dist/'.nojekyll').touch()
