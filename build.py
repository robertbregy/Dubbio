"""Genera il sito e il PDF dalla stessa raccolta, in ordine cronologico."""
from pathlib import Path
from html import escape as e
import json, re, sys, subprocess, math
from functools import lru_cache
from hashlib import sha256

root = Path(__file__).resolve().parent
dist = root/'dist'
site = 'https://robertbregy.github.io/Dubbio/'
data = json.loads((root/'puntate.json').read_text(encoding='utf8'))
eps = data['puntate']
assert len(set(p['id'] for p in eps)) == len(eps)
for p in eps:
    assert re.fullmatch(r'[a-z0-9-]+',p['id']) and p['id'] != "index" and p['link'].startswith('https://')
    if 'in_evidenza' in p:
        assert 1 <= p['in_evidenza'] <= len(p['lettori'])
    for k in ('illustrazione','fumetto','video','trascrizione','manifesto'):
        if p.get(k) and not (dist/p[k]).is_file():
            raise FileNotFoundError(p[k])

def preview(p, side):
    prefix = '' if p['id']=='natale' else p['id']+'-'
    return f'media/{prefix}{side}'

if '--solo-web' not in sys.argv:
    from anteprime import genera
    genera(dist,data)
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

@lru_cache(maxsize=None)
def resource(file):
    version=sha256((dist/file).read_bytes()).hexdigest()[:10]
    return f'{e(file)}?v={version}'

def film(p,style='hot'):
    if not p.get('video'): return ''
    txt=resource(p['trascrizione']) if p.get('trascrizione') else ''
    return f'<a class="btn {style}" data-film href="{resource(p["video"])}" data-txt="{txt}" data-title="{title(p)}" aria-label="Guarda il corto · {title(p)} · {e(p["durata"])}">{icon("play")}Guarda il corto <span>{e(p["durata"])}</span></a>'
def title(p):
    return e(' '.join(p['apertura'].split()))

def social(p):
    url = f'{site}{p["id"]}.html'
    image = f'{site}media/anteprima-{p["id"]}.jpg'
    heading = title(p) + ' · Le avventure di Dubbio'
    description = e(p['domanda']) + ' ' + e(data['sottotitolo'])
    alt = title(p) + ' ' + e(p['alt'])
    return f'''<link rel="canonical" href="{url}">
<meta property="og:type" content="article">
<meta property="og:locale" content="it_IT">
<meta property="og:site_name" content="Le avventure di Dubbio">
<meta property="og:title" content="{heading}">
<meta property="og:description" content="{description}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{image}">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{alt}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{heading}">
<meta name="twitter:description" content="{description}">
<meta name="twitter:image" content="{image}">
<meta name="twitter:image:alt" content="{alt}">'''

def thumb(p):
    return f'<img width="1402" height="1122" loading="lazy" src="{e(p["illustrazione"])}" alt="">'

def card(p,current):
    url='' if current else p['id']+'.html'
    number=len(p['lettori'])
    caption='1 scambio' if number==1 else f'{number} scambi'
    exchanges=f'<a class="line" href="{url}#lettori" aria-label="{caption} con i lettori · {title(p)}">{caption}</a>' if number else ''
    mark=' · <strong>Sei qui</strong>' if current else ''
    active=' aria-current="page"' if current else ''
    return f'''<li class="episode">{thumb(p)}
    <div><span>{label(p)} · {e(p['data'])}{mark}</span>
    <h3><a href="{url}#testo" data-id="{p['id']}"{active}>{title(p)} <span aria-hidden="true">{"↑" if current else "→"}</span></a></h3>
    {exchanges}{external(p['link'],'Post su LinkedIn ↗')}</div>
    {film(p,'outline')}</li>'''

def conversation(p):
    # Gli ancoraggi seguono l’ordine originale, indipendente dalla domanda in evidenza.
    def exchange(n,row):
        topic, opening, *reply = row
        paragraphs = ''.join(f'<p>{e(t)}</p>' for t in reply)
        selected=' open' if n==p.get('in_evidenza') else ''
        return f'''<details id="scambio-{n}"{selected}><summary>{e(topic)}</summary>
        <p>{e(opening)}</p><div class="answer"><b>Robert</b>{paragraphs}</div>
        <button type="button" class="link share" hidden>{icon('condividi')}Condividi lo scambio</button></details>'''
    rows=list(enumerate(p['lettori'],1))
    if p.get('in_evidenza'):
        rows.insert(0,rows.pop(p['in_evidenza']-1))
    threads = ''.join(exchange(n,row) for n,row in rows)
    notes = p.get('dialogo')
    if not notes:
        return '<div class="list">'+threads+'</div>'
    return f'''<div class="opening"><p>{e(notes['apertura'])}</p>
    <div class="answer"><b>Robert</b><p>{e(notes['risposta'])}</p></div></div>
    <div class="list">{threads}</div>
    <div class="coda"><p>{e(notes['chiusura'])}</p>
    <div class="banter"><img src="gatto.svg" alt="" width="54" height="47">
    <div><b>Dubbio</b><p>«{e(notes['gatto'])}»</p>
    <b>Elio</b><p>«{e(notes['replica'])}»</p>
    <b>Dubbio</b><p>«{e(notes['finale'])}»</p></div></div></div>'''

def build(p):
    logo='<a class="logo" href="index.html" aria-label="Le avventure di Dubbio, pagina iniziale"><img src="gatto.svg" width="54" height="47" alt=""><span><small>Le<span class="ink" aria-hidden="true"><svg viewBox="0 0 50 27" class="hand"><path pathLength="1" d="M15 14C11 8 1 19 4 24C7 29 17 14 21 2C18 10 11 26 17 24Q21 23 27 12C20 28 27 28 38 10C37 16 46 20 39 24Q35 26 32 22Q37 24 47 16"/><path pathLength="1" d="M29 6l.5-1"/></svg><svg viewBox="0 0 12 10" class="insert"><path pathLength="1" d="M1 9L6 1L11 8"/></svg></span> avventure di</small> Dubbio<span class="red">.</span></span></a>'
    opening=text(p['apertura']).replace('\n','<br>')
    reader=conversation(p)
    author=e(data['autore'])
    question=e(p['domanda'])
    story=[]
    for i,t in enumerate(p['testo']):
        if t==p.get('domanda_post',p['domanda']):
            story.append(f'<div class="pull"><blockquote>{text(t)}</blockquote><button class="link share" hidden>{icon("condividi")}Condividi la domanda</button></div>')
        else: story.append('<p>'+e(t)+'</p>')
        if i==2 and p.get('manifesto'):
            story.append(f'<a class="link" data-image href="{e(p["manifesto"])}" data-info="{e(p.get("didascalia",p["tema"]))}">{icon("foto")}{e(p.get("pulsante","Guarda la copertina"))}</a>')
    left=''.join(story)
    minutes=math.ceil(len(' '.join(p.get('racconto') or p['testo']).split())/200)
    extra=''.join(card(other,other is p) for other in eps)
    to_readers=''
    if p.get('in_evidenza'):
        n=p['in_evidenza']
        to_readers=f'<a href="#scambio-{n}" class="link" data-open="scambio-{n}">{icon("striscia")}Leggi lo scambio in evidenza <span aria-hidden="true">↓</span></a>'
    pos=eps.index(p)
    next_chapter=''
    if pos+1 < len(eps):
        following=eps[pos+1]
        next_chapter=f'<a class="continue" href="{following["id"]}.html#testo"><span>Continua con il {label(following).lower()}</span><b>{title(following)} <span aria-hidden="true">→</span></b></a>'
    start=f'<span>È la prima volta che incontri Dubbio? </span><a class="line" href="{eps[0]["id"]}.html#testo">Comincia dall’inizio →</a>' if pos else ''
    page=2*(eps.index(p)+1)
    pub=e(p['data'])
    chapter=''.join(f'<p id="riga-{n}">{e(t)}</p>' for n,t in enumerate(p.get('racconto',[]),1))
    if chapter:
        chapter=f'<div class="copy chapter">{chapter}</div>'
        selection=f'<div class="choice"><a href="#originale" class="line" data-open="originale">Dopo la storia</a><a href="#striscia" class="line">La striscia</a></div>'
        left=f'<details id="originale"><summary>Dopo la storia</summary><h3>{e(p["titolo"])}</h3><div class="copy">{left}</div></details>'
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
{social(p)}
<link rel="icon" type="image/svg+xml" href="gatto.svg"><link rel="preload" href="font/fraunces/Fraunces_700Bold.ttf" as="font" type="font/ttf" crossorigin>
<link rel="stylesheet" href="{resource('stile.css')}"><script defer src="{resource('lettura.js')}"></script></head>
<body id="inizio" data-story="{p['id']}"><a class="skip" href="#testo">Vai al testo</a>
<header><div class="wrap head">{logo}
<a class="mobile-index" href="#puntate">Capitoli</a>
<button id="toggle" aria-expanded="false" aria-controls="voci" aria-label="Menu">{icon("menu")}{icon("chiudi")}</button>
<nav aria-label="Sezioni" id="voci"><a href="#testo">Il racconto</a><a href="#lettori">I vostri dubbi</a><a href="#puntate">Capitoli</a><a href="#chi">I personaggi</a><a href="#libro">Il libro</a>{external(p['link'],'Discutiamone su LinkedIn ↗')}</nav>
<a href="#libro" class="btn outline">{icon("leggi")}Il libro</a></div>
<div class="wrap intro"><p>Un papà, suo figlio e un gatto nero seduto sul tasto Invio.</p><nav aria-label="Discussione">{external(p['link'],'Discutiamone su LinkedIn')}</nav></div></header>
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
<p class="subtitle">{e(p["capitolo"])} · Racconta Elio</p>
{selection}{chapter}{left}</article>
<aside id="striscia">
<div class="comic-head"><h3>{icon("striscia")}La striscia</h3><a href="{e(p["fumetto"])}?v=elio" data-image data-info="La striscia di Dubbio" class="link">{icon("zoom")}Ingrandisci</a></div>
<a href="{e(p["fumetto"])}?v=elio" data-image data-info="La striscia di Dubbio" class="art"><img loading="lazy" src="{e(p["fumetto"])}?v=elio" width="1024" height="1536" alt="{e(p["descrizione"])}"></a>
<details class="script"><summary>Leggi la striscia in testo</summary><p>{e(p["descrizione"])}</p></details>
</aside>
<div class="after-story">{next_chapter}{to_readers}</div>
</section>
<section class="wrap duo reader voices" id="lettori" aria-labelledby="discussione">
<div class="readers-intro"><h2 id="discussione">I vostri dubbi<span class="red">.</span></h2>
<p>Ho rielaborato alcuni dei nostri scambi su LinkedIn, senza riportare i nomi.</p>
</div>{reader}
<div class="join">{external(p['link'],'Partecipa alla discussione su LinkedIn ↗')}</div></section>
<section class="wrap archive" id="puntate"><h2>Capitoli<span class="red">.</span></h2>
<ul>{extra}</ul></section>
<section class="dark" id="libro"><div class="wrap duo">
<div><div class="eyebrow">{icon("leggi")}Il libro</div><h2>Le avventure di Dubbio<span class="red">.</span></h2>
<p>A sinistra Elio racconta la sua versione. A destra c’è la striscia. Ogni tanto le due versioni coincidono.</p>
<div class="actions"><a href="{resource('Dubbio.pdf')}" class="btn light" download="Dubbio.pdf">{icon("pdf")}Scarica il PDF</a>
<a class="line" href="{resource('Dubbio.pdf')}" target="_blank" rel="noopener">Sfoglia il libro</a></div>
<p class="fine">Edizione del {e(data["edizione"])}{size}</p></div>
<a class="spread" href="{resource('Dubbio.pdf')}#page={page}" target="_blank" rel="noopener" aria-label="Apri il {label(p).lower()} nel PDF">
<img width="687" height="1050" loading="lazy" src="{resource(preview(p,'sinistra')+'.jpg')}" alt=""><img width="687" height="1050" loading="lazy" src="{resource(preview(p,'destra')+'.jpg')}" alt=""></a>
</div></section>
<section id="chi" class="wrap cast" aria-labelledby="personaggi">
<h2 id="personaggi">I personaggi<span class="red">.</span></h2>
<div class="portraits">
<article id="elio"><div class="portrait"><img src="media/risposta-aperta.jpg?v=elio" alt="" loading="lazy"></div>
<div><h3>Elio</h3><p class="speaker">Secondo Dubbio</p></div>
<p>«È il papà che abita a casa mia. A tavola dice sempre a suo figlio di mettere via il telefono. Ieri il bambino gli ha chiesto che ore fossero. Elio ha preso il telefono. Sono passati venti minuti e ancora non sappiamo che ore sono.»</p></article>
<article id="dubbio"><div class="portrait"><img src="media/quiz.jpg" alt="" loading="lazy"></div>
<div><h3>Dubbio</h3><p class="speaker">Secondo Elio</p></div>
<p>«L’ho disegnato per fare gli auguri di Natale. Il giorno dopo è uscito dallo schermo e si è seduto sul tasto Invio. Per farlo spostare devo spiegargli cosa sto per mandare e a chi. A volte, quando ho finito di spiegarglielo, cancello tutto.»</p></article>
<article id="figlio"><div class="portrait"><img src="media/risposta-aperta.jpg?v=elio" alt="Il bambino di spalle." loading="lazy"></div>
<div><h3>Il figlio</h3><p class="speaker">Con parole sue</p></div>
<p>«Papà dice che nella mia foto si vede solo la nuca. Lo so. L’ho scelta io. A Dubbio ho detto di scegliere la sua. È da ieri che mi chiede se secondo me si vede che ha un baffo storto.»</p></article>
</div>
<a class="line" href="natale.html#testo">Come si sono conosciuti →</a>
</section>
</main>
<footer class="wrap">{logo}<span>Una rubrica di {author}</span><a href="#inizio">Torna in alto</a></footer>
<dialog aria-label="Galleria" id="viewer"><div class="bar"><b></b><button aria-label="Chiudi">{icon('chiudi')}</button></div><div class="content"></div><a class="transcript" hidden target="_blank" rel="noopener">Trascrizione del corto</a></dialog>
<span id="notice" role="status"></span></body></html>'''

for p in eps:
    (dist/(p['id']+'.html')).write_text(build(p),encoding='utf8')
(dist/'index.html').write_bytes((dist/(eps[-1]['id']+'.html')).read_bytes())
(dist/'.nojekyll').touch()
