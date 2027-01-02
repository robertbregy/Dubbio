"""Genera il sito e il PDF dalla stessa raccolta, in ordine cronologico."""
from pathlib import Path
from html import escape as e
import json, re, sys, subprocess, math
from functools import lru_cache
from hashlib import sha256
from serie import indice, puntata, verifica_indirizzi
from libro import Libro
import notturno
from rilascio import attesi, registra, verifica_dist, verifica_impronte, verifica_uscite

root = Path(__file__).resolve().parent
dist = root/'dist'
site = 'https://robertbregy.github.io/Dubbio/'
data = json.loads((root/'puntate.json').read_text(encoding='utf8'))
eps = data['puntate']
verifica_indirizzi(eps)
anteprima = '--anteprima' in sys.argv
verifica_uscite(eps, anteprima)
verifica_dist(dist, eps, anteprima, prima=True)
if '--solo-web' in sys.argv and not anteprima:
    verifica_impronte(dist, attesi(eps), solo_risorse=True)
documento = '<html lang="it" data-anteprima>' if anteprima else '<html lang="it">'
robots = '<meta name="robots" content="noindex,nofollow,noarchive">' if anteprima else ""
gruppi = indice(data)
graffi = notturno.margini(eps)
for p in eps:
    if 'in_evidenza' in p:
        assert 1 <= p['in_evidenza'] <= len(p['lettori'])
    for number, replies in p.get('repliche', {}).items():
        if number not in {str(i) for i in range(1, len(p['lettori']) + 1)}:
            raise ValueError(f"Scambio {number} inesistente in {p['id']}")
        if not all(isinstance(pair, list) and len(pair) >= 2 for pair in replies):
            raise ValueError(f"Replica incompleta nello scambio {number} di {p['id']}")
    for k in ('illustrazione','fumetto','video','trascrizione','manifesto','locandina'):
        if p.get(k) and not (dist/p[k]).is_file():
            raise FileNotFoundError(p[k])

def preview(p, side):
    prefix = '' if p['id']=='natale' else p['id']+'-'
    return f'media/{prefix}{side}'

libro = Libro(root)
pagine = libro.pagine
if '--solo-web' not in sys.argv:
    from anteprime import genera
    genera(dist,data)
    libro.generate()
    for p in eps:
        destra = pagine[p['id']][1]
        for side,page in [('sinistra',destra-1),('destra',destra)]:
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
def text(t):
    return e(t[:-1])+'<span class="red">'+t[-1]+'</span>' if t.endswith(('?','.')) else e(t)
def external(url,name):
    if not url: return ''
    return f'<a class="line" rel="noopener noreferrer" target="_blank" href="{e(url)}">{name}</a>'

@lru_cache(maxsize=None)
def resource(file):
    version=sha256((dist/file).read_bytes()).hexdigest()[:10]
    return f'{e(file)}?v={version}'

def dopo_corto(p):
    return f' data-after="«{e(p["dopo_corto"])}»"' if p.get('dopo_corto') else ''

def film(p,style='hot',page_link=False):
    if not p.get('video'): return ''
    txt=resource(p['trascrizione']) if p.get('trascrizione') else ''
    video=resource(p['video'])
    href=f'corto-{p["id"]}.html' if page_link else video
    return f'<a class="btn {style}" data-film="{video}" data-next="{successor(p)}" data-slug="{p["id"]}" href="{href}" data-txt="{txt}" data-title="{title(p)}"{dopo_corto(p)} aria-label="Guarda il corto · {title(p)} · {e(p["durata"])}">{icon("play")}Guarda il corto <span>{e(p["durata"])}</span></a>'

def viewer():
    return f'''<dialog aria-label="Galleria" id="viewer"><div class="bar"><b></b><button aria-label="Chiudi">{icon('chiudi')}</button></div><div class="content"></div><button class="clipshare link" hidden>{icon('condividi')}Condividi il corto</button><a class="transcript" hidden target="_blank" rel="noopener">Trascrizione del corto</a><span role="status" class="feedback"></span></dialog>'''

def story_end(p):
    note=''
    watch=film(p,'read',page_link=True)
    if p.get('nota_corto') and p.get('video'):
        note=f'''<div class="cat-note"><img src="gatto.svg" width="45" height="39" alt="Dubbio">
<p>«{e(p['nota_corto'])}»</p></div>'''
    return f'''<div class="story-end">{note}<div class="actions">{watch}
<button type="button" hidden class="link story-share" data-send="{p['id']}.html#testo" data-caption="{title(p)} · Un racconto di {e(data['autore'])}">{icon('condividi')}Condividi il racconto</button></div></div>'''

def title(p):
    return e(' '.join(p['apertura'].split()))

def social(p, page=None, caption=None, detail=None, poster=None, home=False):
    url = site if home else f'{site}{p["id"]}.html'
    image = site + resource(f'media/anteprima-{p["id"]}.jpg')
    heading = title(p) + ' · Le avventure di Dubbio'
    description = e(p.get('invito', p['domanda'])) + ' ' + e(data['sottotitolo'])
    alt = title(p) + ' ' + e(p['alt'])
    if home:
        heading = e(data['titolo']) + ' · ' + e(data['autore'])
        description = 'Un papà, suo figlio e un gatto nero seduto sul tasto Invio. Storie, strisce e corti di ' + e(data['autore']) + '.'
    if page:
        url=site+page
        heading=e(caption)+' · Le avventure di Dubbio'
        description=e(detail)
        if poster:
            image=site+poster
            alt=e(caption)
    if anteprima:
        return f'<meta name="description" content="{description}">'
    return f'''<meta name="description" content="{description}">
<link rel="canonical" href="{url.partition('?')[0]}">
<meta property="og:type" content="{'website' if home else 'article'}">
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
    return f'<img width="1402" height="1122" loading="lazy" src="{small(p)}" alt="">'

def card(p, current, home=False):
    # Anche in una sezione chiusa, ogni puntata mantiene il link per il segnalibro.
    url = '' if current and not home else p['id'] + '.html'
    number = len(p.get('lettori', []))
    links = [f'<a class="line" href="{url}#striscia" aria-label="La striscia · {title(p)}">La striscia</a>']
    if number:
        caption = '1 scambio' if number == 1 else f'{number} scambi'
        links.append(f'<a class="line" href="{url}#lettori" aria-label="{caption} con i lettori · {title(p)}">{caption}</a>')
    if p.get('link'):
        links.append(f'<a class="line" href="{e(p["link"])}" target="_blank" rel="noopener noreferrer" aria-label="Post su LinkedIn · {title(p)}">LinkedIn <span aria-hidden="true">↗</span></a>')
    mark = ''
    if current:
        mark = '<strong> · Ultima uscita</strong>' if home else '<strong> · Sei qui</strong>'
    active = ' aria-current="page"' if current and not home else ''
    topics = ' '.join(p.get(k, '') for k in ('tema', 'etichetta', 'titolo_racconto'))
    return f'''<li class="episode" data-numero="{e(str(p["numero"]))}" data-temi="{e(topics)}">
    {thumb(p)}
    <div class="episode-title"><span>{puntata(p)} · {e(p['data'])}{mark}</span>
    <h3><a href="{url}#testo" data-length="{len(p.get('racconto',[]))}" data-id="{p['id']}"{active}>{title(p)} <span aria-hidden="true">{"↑" if not url else "→"}</span></a></h3></div>
    <div class="episode-links">{''.join(links)}</div>
    {film(p,'outline',page_link=True)}</li>'''


def archive(current, home):
    from itertools import groupby
    chapters = {ep['id']: heading for heading, items in gruppi for ep in items}
    def groups(rows):
        parts = []
        for heading, items in groupby(rows, key=lambda ep: chapters[ep['id']]):
            label = f'<p class="eyebrow group-title">{e(heading)}</p>' if heading else ''
            name = f' aria-label="{e(heading)}"' if heading else ''
            cards = ''.join(card(ep, ep is current, home) for ep in items)
            parts.append(f'<div class="issue-group">{label}<ul{name}>{cards}</ul></div>')
        return ''.join(parts)
    newest = list(reversed(eps))
    result = groups(newest[:3])
    if len(newest) > 3:
        count = len(newest)-3
        label = 'Una puntata precedente' if count == 1 else f'{count} puntate precedenti'
        result += f'<details class="past-issues"><summary>{label}</summary>{groups(newest[3:])}</details>'
    if len(newest) >= 6:
        result = '''<div class="issue-search" role="search" hidden>
<label for="cerca-puntata">Cerca una puntata</label>
<input id="cerca-puntata" type="search" placeholder="Titolo, tema o numero" autocomplete="off">
<button class="line" type="button" hidden>Azzera</button>
<span role="status" aria-live="polite" aria-atomic="true"></span></div>''' + result
    return result



def conversation(p):
    # Gli ancoraggi seguono l’ordine originale, indipendente dalla domanda in evidenza.
    def turn(opening, *reply):
        paragraphs = ''.join(f'<p>{e(t)}</p>' for t in reply)
        return f'<p>{e(opening)}</p><div class="answer"><b>Robert</b>{paragraphs}</div>'
    def exchange(n,row):
        topic, *first = row
        # Le repliche successive restano nello stesso scambio, con un solo link.
        replies = p.get('repliche', {}).get(str(n), [])
        body = turn(*first) + ''.join(turn(*pair) for pair in replies)
        selected=' open' if n==p.get('in_evidenza') else ''
        return f'''<details id="scambio-{n}"{selected}><summary>{e(topic)}</summary>
        {body}
        <button type="button" class="link share" aria-label="Condividi lo scambio · {e(topic)}" hidden>{icon('condividi')}Condividi lo scambio</button></details>'''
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

def marchio():
    return '<a class="logo" href="index.html" aria-label="Le avventure di Dubbio, pagina iniziale"><img src="gatto.svg" width="54" height="47" alt=""><span><small>Le<span class="ink" aria-hidden="true"><svg viewBox="0 0 50 27" class="hand"><path pathLength="1" d="M15 14C11 8 1 19 4 24C7 29 17 14 21 2C18 10 11 26 17 24Q21 23 27 12C20 28 27 28 38 10C37 16 46 20 39 24Q35 26 32 22Q37 24 47 16"/><path pathLength="1" d="M29 6l.5-1"/></svg><svg viewBox="0 0 12 10" class="insert"><path pathLength="1" d="M1 9L6 1L11 8"/></svg></span> avventure di</small> Dubbio<span class="red">.</span></span></a>'

def piega(titolo, contenuto, nota=''):
    if not contenuto: return ''
    didascalia = f'<small>{e(nota)}</small>' if nota else ''
    return f'<details class="fold"><summary class="wrap"><span>{e(titolo)}</span>{didascalia}</summary>{contenuto}</details>'

def build(p, mode="", quote=None):
    logo=marchio()
    opening=text(p['apertura']).replace('\n','<br>')
    reader=conversation(p)
    author=e(data['autore'])
    question=e(p.get('invito',p['domanda']))
    story=[]
    for i,t in enumerate(p['testo']):
        if t==p.get('domanda_post',p['domanda']):
            story.append(f'<div class="pull"><blockquote>{text(t)}</blockquote><button class="link share" aria-label="Condividi la domanda · {e(t)}" hidden>{icon("condividi")}Condividi la domanda</button></div>')
        else: story.append('<p>'+e(t)+'</p>')
        if i==2 and p.get('manifesto'):
            story.append(f'<a class="link" data-image href="{e(p["manifesto"])}" data-info="{e(p.get("didascalia",p["tema"]))}">{icon("foto")}{e(p.get("pulsante","Guarda la copertina"))}</a>')
    left=''.join(story)
    minutes=math.ceil(len(' '.join(p.get('racconto') or p['testo']).split())/200)
    # Dalla home si legge e si riprende la puntata al suo indirizzo permanente.
    home = mode == 'home'
    page_title = e(data['titolo']) if home else title(p) + ' · ' + e(data['titolo'])
    read_url = p['id'] + '.html#testo' if home else '#testo'
    extra=archive(p,home)
    to_readers=''
    if p.get('in_evidenza'):
        n=p['in_evidenza']
        to_readers=f'<a href="#scambio-{n}" class="link" data-open="scambio-{n}">{icon("striscia")}Leggi lo scambio in evidenza <span aria-hidden="true">↓</span></a>'
    pos=eps.index(p)
    next_episode=''
    if pos+1 < len(eps):
        following=eps[pos+1]
        next_episode=f'<a class="continue" href="{following["id"]}.html#testo"><span>Continua con la {puntata(following).lower()}</span><b>{title(following)} <span aria-hidden="true">→</span></b><em>{e(following.get("anticipazione",""))}</em></a>'
    elif pos:
        previous=eps[pos-1]
        next_episode=f'<a class="continue" href="{previous["id"]}.html#testo"><span>Leggi la {puntata(previous).lower()}</span><b>{title(previous)} <span aria-hidden="true">→</span></b></a>'
    start=f'<span>È la prima volta che incontri Dubbio? </span><a class="line" href="{eps[0]["id"]}.html#testo">Comincia dall’inizio →</a>' if pos else ''
    page=pagine[p['id']][0]
    pub=e(p['data'])
    prose=''.join(f'<p id="riga-{n}">{graffi.get((p["id"], t), e(t))}</p>'
                  for n,t in enumerate(p.get('racconto',[]),1))
    if prose:
        prose=f'<div class="copy prose">{prose}</div>'
        selection='<div class="choice"><a href="#striscia" class="line">La striscia ↓</a></div>'
        left=f'<details id="originale"><summary>Dopo la storia</summary><h3>{e(p["titolo"])}</h3><div class="copy">{left}</div></details>'
    else:
        selection=''
        left=f'<div class="copy">{left}</div>'
    book=dist/'Dubbio.pdf'
    size= (f' · {book.stat().st_size/1000000:.1f} MB'.replace('.',',')) if book.exists() else ''
    if mode in ('film', 'quote'):
        return standalone(p,logo,quote,minutes)
    # La home riserva la matita per la stessa riga del racconto, senza copiarne il testo.
    pen_targets = f' data-margini="{prose.count("data-graffio=")}"' if home else ''
    readers = len(p.get('lettori', []))
    target = read_url.split('#')[0] + '#lettori'
    reader_link = f'<a href="{target}">Con i lettori</a>' if readers else ''
    linkedin = external(p['link'],'Discutiamone su LinkedIn')
    if linkedin: linkedin = f'<nav aria-label="Discussione">{linkedin}</nav>'
    racconto = f'''<section id="testo" class="wrap story">
<article>
<div class="meta"><b>{author}</b> <span>{pub}</span><span>{minutes} min di lettura</span></div>
<h2>{text(' '.join(p['apertura'].split()))}</h2>
<p class="subtitle">{puntata(p)} · {e(p["titolo_racconto"])} · Racconta Elio</p>
{selection}{prose}{story_end(p) if prose else ''}{left}</article>
<aside id="striscia">
<div class="comic-head"><h3>{icon("striscia")}La striscia</h3><a href="{resource(p["fumetto"])}" data-image data-info="La striscia di Dubbio" class="link">{icon("zoom")}Ingrandisci</a></div>
<a href="{resource(p["fumetto"])}" data-image data-info="La striscia di Dubbio" class="art"><img loading="lazy" src="{webp(p["fumetto"])}" width="1024" height="1536" alt="{e(p["descrizione"])}"></a>
<details id="trascrizione-striscia" class="script"><summary>Leggi la striscia in testo</summary><p>{e(p["descrizione"])}</p></details>
</aside>
<div class="after-story">{next_episode}{to_readers}</div>
</section>''' if not home else ''
    dialoghi = f'''<section class="wrap duo reader voices" id="lettori" aria-labelledby="discussione">
<div class="readers-intro"><h2 id="discussione">I vostri dubbi<span class="red">.</span></h2>
<p>Ho rielaborato alcuni dei nostri scambi su LinkedIn, senza riportare i nomi.</p>
</div>{reader}
<div class="join">{external(p['link'],'Partecipa alla discussione su LinkedIn ↗')}</div></section>''' if readers and not home else ''
    archivio = f'''<section class="wrap archive" id="puntate"><h2>Tutte le puntate<span class="red">.</span></h2>
{extra}</section>'''
    volume = f'''<section class="dark" id="libro"><div class="wrap duo">
<div><div class="eyebrow">{icon("leggi")}Il libro</div><h2>Le avventure di Dubbio<span class="red">.</span></h2>
<p>A sinistra Elio racconta la sua versione. A destra c’è la striscia. Ogni tanto le due versioni coincidono.</p>
<div class="actions"><a href="{resource('Dubbio.pdf')}" class="btn light" download="Dubbio.pdf">{icon("pdf")}Scarica il PDF</a>
<a class="line" href="{resource('Dubbio.pdf')}" target="_blank" rel="noopener">Sfoglia il libro</a></div>
<p class="fine">Edizione del {e(data["edizione"])}{size}</p></div>
<a class="spread" href="{resource('Dubbio.pdf')}#page={page}" target="_blank" rel="noopener" aria-label="Apri la {puntata(p).lower()} nel PDF">
<img width="687" height="1050" loading="lazy" src="{resource(preview(p,'sinistra')+'.jpg')}" alt=""><img width="687" height="1050" loading="lazy" src="{resource(preview(p,'destra')+'.jpg')}" alt=""></a>
</div></section>'''
    personaggi = f'''<section id="chi" class="wrap cast" aria-labelledby="personaggi">
<h2 id="personaggi">I personaggi<span class="red">.</span></h2>
<div class="portraits">
<article id="elio"><div class="portrait"><img src="{resource("media/ritratti.webp")}" alt="" loading="lazy"></div>
<div><h3>Elio</h3><p class="speaker"><a href="secondo-dubbio-buona-la-prima.html" rel="nofollow">Secondo Dubbio</a></p></div>
<p>«È il papà che abita a casa mia. A tavola dice sempre a suo figlio di mettere via il telefono. Ieri il bambino gli ha chiesto che ore fossero. Elio ha preso il telefono. Sono passati venti minuti e ancora non sappiamo che ore sono.»</p></article>
<article id="dubbio"><div class="profilo">
<h3><a href="secondo-dubbio.html" rel="nofollow" aria-label="Dubbio · Sfoglia il taccuino"><span class="portrait"><img src="{resource("media/ritratti.webp")}" alt="" loading="lazy"></span>Dubbio</a></h3>
<p class="speaker">Secondo Elio</p></div>
<p>«L’ho disegnato per fare gli auguri di Natale. Il giorno dopo è uscito dallo schermo e si è seduto sul tasto Invio. Per farlo spostare devo spiegargli cosa sto per mandare e a chi. A volte, quando ho finito di spiegarglielo, cancello tutto.»</p></article>
<article id="figlio"><div class="portrait"><img src="{resource("media/ritratti.webp")}" alt="Il bambino di spalle." loading="lazy"></div>
<div><h3>Il figlio</h3><p class="speaker">Con parole sue</p></div>
<p>«Papà dice che nella mia foto si vede solo la nuca. Lo so. L’ho scelta io. A Dubbio ho detto di scegliere la sua. È da ieri che mi chiede se secondo me si vede che ha un baffo storto.»</p></article>
</div>
<a class="line" href="natale.html#testo">Come si sono conosciuti →</a>
</section>'''
    if home:
        contents = archivio + gallery(p, True) + volume + personaggi
    else:
        nota = '1 scambio' if readers == 1 else f'{readers} scambi'
        contents = ''.join((racconto, piega('Con i lettori', dialoghi, nota),
                            gallery(p, False), piega('Puntate', archivio),
                            piega('Il libro', volume, 'PDF'), piega('Personaggi', personaggi)))
    return f'''<!doctype html>
{documento}<head><meta charset="utf-8">{robots}<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{page_title} | {author}</title>
<meta name="author" content="{author}"><meta name="theme-color" content="#fcfbf8">
{social(p,home=home)}
<link rel="icon" type="image/svg+xml" href="gatto.svg"><link rel="preload" href="font/fraunces/Fraunces_700Bold.ttf" as="font" type="font/ttf" crossorigin>
<link rel="stylesheet" href="{resource('stile.css')}"><script defer src="{resource('lettura.js')}"></script><script defer src="{resource('corti.js')}"></script></head>
<body id="inizio" class="{'front' if home else 'chapter'}" data-story="{p['id']}"{pen_targets}><a class="skip" href="{read_url}">Vai al testo</a>
<header><div class="wrap head">{logo}
<a class="mobile-index" href="#puntate">Puntate</a>
<button id="toggle" aria-expanded="false" aria-controls="voci" aria-label="Menu">{icon("menu")}{icon("chiudi")}</button>
<nav aria-label="Sezioni" id="voci"><a href="{read_url}">Racconto</a><a href="#puntate">Puntate</a><a href="vignette.html">Vignette</a>{reader_link}<a href="#chi">Personaggi</a><a href="#libro">Il libro</a>{external(p['link'],'Discutiamone su LinkedIn ↗')}</nav>
<a href="#libro" class="btn outline">{icon("leggi")}Il libro</a></div>
<div class="wrap intro"><p>Un papà, suo figlio e un gatto nero seduto sul tasto Invio.</p>{linkedin}</div></header>
<main>
<section class="wrap hero" aria-labelledby="titolo">
<div class="eyebrow">{icon("zampa")}{puntata(p)} <i aria-hidden="true">/</i> <span>{e(p.get("etichetta",p["tema"]))}</span></div>
<h1 id="titolo" class="{'long' if len(p['apertura'])>19 else 'short'}">{opening}</h1>
<img srcset="{variants(p)}" sizes="(max-width:790px) 94vw, min(50vw, 685px)" class="cover" fetchpriority="high" width="1402" height="1122" src="{e(p["illustrazione"])}" alt="{e(p["alt"])}">
<p class="deck">{question}</p>
<div class="actions"><a class="btn hot" href="{read_url}">{icon("leggi")}Leggi la puntata</a>{film(p,'read',page_link=True)}</div>
<div class="first"><div id="first-visit">{start}</div><a id="resume" hidden class="line"></a></div>
</section>
{contents}
</main>
<div class="farewell wrap"><a href="secondo-dubbio.html" rel="nofollow" aria-label="Dubbio · Sfoglia il taccuino"><img src="gatto.svg" width="54" height="47" alt="Dubbio"></a>{e(p.get('congedo',''))}</div>
<footer class="wrap">{logo}<span>Una rubrica di {author}</span><a href="#inizio">Torna in alto</a></footer>
{viewer()}
<span id="notice" role="status"></span></body></html>'''

from PIL import Image, ImageDraw, ImageFont, ImageOps

@lru_cache(None)
def webp(src,w=0):
    dest=src.rsplit('.',1)[0]+(f'-{w}' if w else '')+'.webp'
    if dest==src: return resource(src)
    if not (dist/dest).exists() or (dist/dest).stat().st_mtime<(dist/src).stat().st_mtime:
        with Image.open(dist/src) as img:
            if w: img.thumbnail((w,2*w),Image.Resampling.LANCZOS)
            img.save(dist/dest,quality=88,method=5)
    return resource(dest)

def small(p):return webp(p['illustrazione'],320)
def variants(p):
    return ', '.join(f"{webp(p['illustrazione'],w)} {w}w" for w in (720,1402))

def panel_url(frame):
    return resource(f'media/battuta-{frame}.jpg')

def quote_url(slug, line, frame):
    taglio = data.get('tagli_anteprime',{}).get(slug, '')
    version = sha256((panel_url(frame) + line + str(taglio)).encode()).hexdigest()[:10]
    return f'dubbio-{slug}.html?v={version}'

def vignette(episodi):
    for ep in reversed(episodi):
        for item in ep.get('dubbi', []):
            yield ep, item


def scheda(ep, item, raccolta=False):
    slug,line,frame=item
    link=quote_url(slug,line,frame)
    caption='«'+e(line)+'»'
    source=f' id="vignetta-{slug}"' if raccolta else ''
    descrizione=ep.get('scene',{}).get(slug,'')
    alt=e(descrizione)+' '+caption if descrizione else caption
    return f'''<article{source}><a href="{link}"><img loading="lazy" width="720" height="900" src="{panel_url(frame)}" alt="{alt}"><span>{puntata(ep)} · {title(ep)}</span></a>
<button class="link" hidden data-send="{link}" data-caption="{caption}" aria-label="Condividi la battuta · {puntata(ep)} · {caption}">{icon("condividi")}Condividi la battuta</button></article>'''


def gallery(p,home):
    from itertools import islice
    rows = list(islice(vignette(eps),3)) if home else list(vignette([p]))
    if not rows: return ''
    cards = ''.join(scheda(ep,item) for ep,item in rows)
    area = f'<div class="panels">{cards}</div>' if cards else ''
    return f'''<section class="wrap quotes count-{min(len(rows),3)}" id="dubbi">
<div class="quote-head"><h2>I dubbi di Dubbio<span class="red">.</span></h2>
<a class="line" href="vignette.html">Tutte le vignette →</a></div>{area}</section>'''


def raccolta():
    sezioni=[]
    for intestazione,episodi in reversed(gruppi):
        cards=''.join(scheda(ep,item,True) for ep,item in vignette(episodi))
        if not cards: continue
        label=f'<h2 class="eyebrow">{e(intestazione)}</h2>' if intestazione else ''
        sezioni.append(f'<section>{label}<div class="panels">{cards}</div></section>')
    heading='I dubbi di Dubbio'
    cover=resource('media/raccolta.jpg') if (dist/'media/raccolta.jpg').exists() else None
    meta=social(eps[-1], 'vignette.html', heading, 'Tutte le vignette di Robert Bregy, raccolte per capitolo.',cover)
    return f'''<!doctype html>
{documento}<head><meta charset="utf-8">{robots}<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{heading} · Vignette di {e(data['autore'])}</title>{meta}
<link rel="icon" href="gatto.svg"><link rel="stylesheet" href="{resource('stile.css')}"><script defer src="{resource('corti.js')}"></script></head>
<body class="single raccolta" id="inizio"><header class="wrap head">{marchio()}<a class="line" href="index.html#puntate">Tutte le puntate</a></header>
<main class="wrap"><h1>{heading}<span class="red">.</span></h1>
<p class="deck">«Elio dice che le ho tolte dal contesto. Era lui, il contesto.»</p>
{''.join(sezioni)}</main>
<footer class="wrap">{marchio()}<span>Una rubrica di {e(data['autore'])}</span><a href="#inizio">Torna in alto</a></footer>
<span id="notice" role="status"></span></body></html>'''

def quote_preview(slug,line,frame):
    name=f'media/dubbio-{slug}.jpg'
    canvas=Image.new('RGB',(1200,630),'#fcfbf8')
    # L'anteprima ha già il nome dell'autore a sinistra.
    source=root/f'grafica/battuta-{frame}.jpg'
    if not source.is_file(): source=dist/f'media/battuta-{frame}.jpg'
    # La finestra a destra esclude il fumetto e conserva la scritta del telefono.
    top,focus = data.get('tagli_anteprime',{}).get(slug, (214,.5))
    with Image.open(source) as originale:
        crop=ImageOps.fit(originale.crop((0,top,720,900)),(520,630),centering=(focus,.5))
    canvas.paste(crop,(680,0))
    pen=ImageDraw.Draw(canvas)
    font=lambda size:ImageFont.truetype(str(dist/'font/fraunces/Fraunces_700Bold.ttf'),size)
    pen.text((54,60),'I dubbi di Dubbio',font=font(37),fill='#bf291c')
    # Evita di separare l'articolo o l'ausiliare dalla parola successiva.
    words=re.findall(r"(?:(?:il|lo|la|gli|i|le|l’hai) )?\S+", '«'+line+'»')
    rows=[''];face=font(60)
    for word in words:
        test=(rows[-1]+' '+word).strip()
        if face.getlength(test)>575: rows.append(word)
        else: rows[-1]=test
    pen.multiline_text((50,298-36*len(rows)),'\n'.join(rows),font=face,fill='#171615',spacing=8)
    pen.text((54,535),data['autore'],font=font(28),fill='#5a554e')
    canvas.save(dist/name,quality=90,optimize=True)
    return resource(name)

def successor(p):
    return next((q["id"] for q in eps[eps.index(p)+1:] if q.get("video")), "")

def standalone(p,logo,quote,minutes):
    slug=p['id']
    if quote:
        key,line,frame=quote
        page=quote_url(*quote)
        caption='«'+line+'»'
        meta=social(p,page,caption,caption+' Una vignetta di '+data['autore']+' dalla puntata «'+' '.join(p['apertura'].split())+'».',quote_preview(*quote))
        scene=p.get('scene',{}).get(key,'')
        alt=(e(scene)+' '+e(caption)).strip()
        body=f'''<img class="panel" width="720" height="900" src="{panel_url(frame)}" alt="{alt}">'''
        extras=f'<a class="line" download="Dubbio-{key}.jpg" href="{panel_url(frame)}">Salva la vignetta</a>'
        back='I dubbi di Dubbio'
        actions=f'''<div class="routes">
<a class="btn hot" href="{slug}.html#testo">{icon('leggi')}Leggi il racconto <span>{minutes} min</span></a>
{film(p,'outline',page_link=True)}</div>
<div class="panel-links"><button hidden class="link" data-send="{page}" data-caption="{e(caption)}">{icon('condividi')}Condividi la battuta</button>
{extras}</div>'''
    else:
        page=f'corto-{slug}.html'
        caption='Il corto · '+ ' '.join(p['apertura'].split())
        invito=p.get('invito',p['domanda'])
        meta=social(p,page,caption,p['durata']+' · '+invito)
        body=f'''<div class="screen"><video aria-label="{title(p)}"{dopo_corto(p)} controls playsinline preload="metadata" poster="{resource(p['locandina']) if p.get('locandina') else webp(p['illustrazione'],720)}" src="{resource(p['video'])}"></video></div>'''
        extras=f'<a class="line" href="{resource(p["trascrizione"])}">Trascrizione del corto</a>'
        back='Tutte le puntate'
        actions=f'''<p>{e(invito)}</p>
<div class="actions"><a class="btn hot" href="{slug}.html#testo">Leggi il racconto</a>
<button hidden class="link" data-send="{page}" data-caption="{e(caption)}">{icon('condividi')}Condividi il corto</button></div>
{extras}'''
    return f'''<!doctype html>
{documento}<head><meta charset="utf-8">{robots}<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(caption)} · Dubbio</title>{meta}
<link rel="icon" href="gatto.svg"><link rel="stylesheet" href="{resource('stile.css')}"><script defer src="{resource('corti.js')}"></script></head>
<body class="single" data-story="{slug}" data-next="{successor(p)}"><header class="wrap head">{logo}<a class="line" href="{'vignette.html#vignetta-'+key if quote else 'index.html#puntate'}">{back}</a></header>
<main class="wrap solo">{body}<div><div class="eyebrow">{icon('zampa')}{puntata(p)}</div>
<h1>{title(p)}</h1>{actions}
<p class="by">Una rubrica di {e(data['autore'])}</p></div></main>
{viewer() if quote and p.get('video') else ''}
<span id="notice" role="status"></span></body></html>'''

for p in eps:
    name=p['id']
    (dist/(name+'.html')).write_text(build(p),encoding='utf8')
    if p.get('video'):
        (dist/f'corto-{name}.html').write_text(build(p,'film'),encoding='utf8')
    for row in p.get('dubbi',[]):
        (dist/f'dubbio-{row[0]}.html').write_text(build(p,'quote',row),encoding='utf8')
(dist/'index.html').write_text(build(eps[-1],'home'),encoding='utf8')
(dist/'vignette.html').write_text(raccolta(),encoding='utf8')
notturno.genera(dist, resource)
(dist/'.nojekyll').touch()
nomi = verifica_dist(dist, eps, anteprima)
if not anteprima:
    if '--solo-web' in sys.argv:
        verifica_impronte(dist, nomi, solo_risorse=True)
    registra(dist, nomi)
