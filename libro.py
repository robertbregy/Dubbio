#!/usr/bin/env python3
"""Genera il libro di Dubbio da puntate.json. Dipendenza: reportlab >= 4."""
from pathlib import Path
from io import BytesIO
import struct, zlib
from serie import indice, puntata
from typing import NamedTuple
import argparse
import json
import math
import re
from reportlab import rl_config
from itertools import groupby
from pdf_accessibile import LibroCanvas, decorazione
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics, pdfdoc
from reportlab.pdfbase.ttfonts import TTFont, TTFontMaker

rl_config.useA85 = 0  # Mantiene i JPEG originali, senza ricodifica.
SITE = "https://robertbregy.github.io/Dubbio/"
W, H, M = 612, 936, 55
BODY, FIRST, CONT, LAST = 14.25, 147, 97, H-71
LEADING, SCENE, END_GAP = 18.35, 7.5, 16
PAPER, INK, PENCIL, FADE = '#fdf9f0', '#24211d', '#b83524', '#675e53'
K, R, GRAY = "#181819", "#d83124", "#504E4B"
WHITE, LINE, YELLOW = "#ffffff", "#cecec9", "#ffbb29"
FILES = {
    "Fraunces": "fraunces/Fraunces_700Bold.ttf",
    "Fine": "fraunces/Fraunces_400Regular.ttf",
    "Sans": "dm-sans/DMSans_400Regular.ttf",
    "SansB": "dm-sans/DMSans_700Bold.ttf",
    "Lora": "lora/Lora_400Regular.ttf",
    "LoraB": "lora/Lora_700Bold.ttf",
}


def width(s, face, size, tracking=0):
    return pdfmetrics.stringWidth(s, face, size) + (len(s)-1) * tracking


def fit(s, face, size, width_max, tracking=0):
    base = width(s, face, size)
    return min(size, size * (width_max-(len(s)-1)*tracking) / max(1,base))


def wrap(text, font, size, measure, story=False):
    """Minimizza le righe troppo corte e le ultime righe di una sola parola."""
    words = text.split()
    n = len(words)
    space = width(' ', font, size)
    sizes = [width(w, font, size) for w in words]
    costs = [math.inf]*n + [0]
    ends = [None]*n
    for lo in range(n-1,-1,-1):
        used = -space
        for hi in range(lo+1,n+1):
            used += space + sizes[hi-1]
            if used > measure + .001:
                break
            slack = 1 - used/measure
            cost = .018 + costs[hi] + (slack**2 if hi < n else max(0, slack-.72)**2*2)
            if story and hi < n:
                # Evita di lasciare da soli articoli e preposizioni a fine riga.
                if words[hi-1].lower() in ('i','il','la','gli','le','un','una','lo','in','di','con','per','a','al','e','che','da','mi','si','ti'):
                    cost += .05
                if words[hi-1].endswith(('.', '?', '!', '»', ',', '…')):
                    cost -= .025
            if hi == n and lo and hi-lo == 1:
                cost += .26
            if cost < costs[lo]:
                ends[lo], costs[lo] = hi, cost
    lines, i = [], 0
    while i < n:
        if ends[i] is None:
            raise ValueError("Parola troppo lunga per la colonna: " + words[i])
        lines.append(' '.join(words[i:ends[i]]))
        i = ends[i]
    return lines


def titolo_racconto(ep):
    return ep.get('titolo_racconto') or ep['titolo']


def titolo(ep):
    return ' '.join(ep['apertura'].split())


def matita(directory):
    """Usa il Caveat del sito, anche nelle copie prodotte senza rete."""
    if 'Caveat' in pdfmetrics.getRegisteredFontNames():
        return
    raw = (directory/'caveat/Caveat-Bold.woff').read_bytes()
    if raw[:8] != b'wOFF\x00\x01\x00\x00':
        raise ValueError('Atteso un carattere TrueType in formato WOFF 1')
    font = TTFontMaker()
    for i in range(struct.unpack_from('>H', raw, 12)[0]):
        tag, start, n, size = struct.unpack_from('>4sIII', raw, 44+i*20)
        block = raw[start:start+n]
        font.add(tag.decode('ascii'), zlib.decompress(block) if size > n else block)
    pdfmetrics.registerFont(TTFont('Caveat', BytesIO(font.makeStream())))


class Riga(NamedTuple):
    text: str
    face: str
    pad: float
    penalty: int
    inset: float
    size: float
    par: int


def impagina(ep):
    """Il ritmo cambia per scena. Le battute ravvicinate restano insieme."""
    body = ep.get('racconto') or ep['testo']
    lines = []
    # Le indicazioni redazionali usano i numeri dei capoversi originali, da 1.
    pauses = set(ep.get('stacchi_libro', ()))
    joins = set(ep.get('unisci_libro', ()))
    valid = set(range(2,len(body)+1))
    if not (pauses | joins) <= valid or pauses & joins:
        raise ValueError("Stacchi o unioni da controllare per " + ep['id'])
    blocks = []
    for n, phrase in enumerate(body, 1):
        if n in joins:
            if phrase.lstrip().startswith('«') or blocks[-1][1].lstrip().startswith('«'):
                raise ValueError("Mantieni i dialoghi a capo in " + ep['id'])
            first, previous = blocks[-1]
            blocks[-1] = (first, previous+' '+phrase)
        else:
            blocks.append((n, phrase))
    previous_dialogue = False
    for i,(n,p) in enumerate(blocks):
        dialogue = p.lstrip().startswith('«')
        exchange = dialogue and previous_dialogue
        scene = n in pauses or (not pauses and not dialogue and previous_dialogue)
        previous_dialogue = dialogue
        inset = 17 if dialogue else 0
        closing = (i == len(blocks)-1 and len(blocks)>1 and
                   width(p,'Fine',19)<W-2*M-inset-35)
        face, size = ('Fine',19) if closing else ('Lora',BODY)
        hanging = width('«',face,size) if dialogue else 0
        paragraph = wrap(p, face, size, W-2*M-inset-hanging, story=True)
        for j, line in enumerate(paragraph):
            if j:
                penalty = 1600 if j == 1 or j == len(paragraph)-1 else 125
                lines.append(Riga(line,face,0,penalty,inset+hanging,size,i))
            else:
                pad = END_GAP if closing else SCENE if scene else 0
                penalty = 2500 if closing else 0 if scene else 9 if exchange else 2
                lines.append(Riga(line,face,pad,penalty,inset,size,i))
    if not lines:
        raise ValueError('Puntata senza testo')
    # Per ciascun inizio scegli il minor numero di pagine, poi la ripartizione
    # con margini inferiori più equilibrati e il minor numero di frasi spezzate.
    n = len(lines)
    plans = [None]*n + [(0, 0, n)]
    for lo in range(n-1, -1, -1):
        room = LAST - (CONT if lo else FIRST)
        used = 0
        for hi in range(lo+1, n+1):
            if hi > lo+1:
                used += LEADING + lines[hi-1].pad
            if used > room:
                break
            pages, cost, _ = plans[hi]
            cost += ((room-used)/18)**2
            if hi < n:
                cost += lines[hi].penalty
            candidate = (1+pages, cost, hi)
            if plans[lo] is None or candidate < plans[lo]:
                plans[lo] = candidate
    pieces = []
    start = 0
    while start < n:
        end = plans[start][2]
        pieces.append(lines[start:end])
        start = end
    return pieces


class Libro:
    def __init__(self, root):
        self.data = json.loads((root/'puntate.json').read_text(encoding='utf-8'))
        self.out = (root/'dist').resolve()
        self.stories = self.data['puntate']
        self.pubblicate = {tuple(row) for row in json.loads(
            (root/'pubblicate.json').read_text(encoding='utf-8'))}
        if not self.stories:
            raise ValueError('Aggiungere almeno una puntata prima di stampare.')
        for face,path in FILES.items():
            pdfmetrics.registerFont(TTFont(face,str(self.out/'font'/path)))
        matita(self.out/'font')
        self.gruppi = indice(self.data)
        self.aperture = {gruppo[0]['id']: i for i,(label,gruppo) in enumerate(self.gruppi) if label}
        self.fogli = {}
        self.pagine = {}
        # Le puntate restano in sequenza cronologica. Ogni doppia pagina
        # finale accosta l’ultima pagina del racconto alla sua striscia.
        page = 2
        for ep in self.stories:
            key = ep['id']
            parts = self.fogli[key] = impagina(ep)
            comic = page + len(parts) + int(len(parts)%2 == 0)
            self.pagine[key] = (page, comic)
            page = comic + 1
        self.indici = self.index_pages()
        self.rimandi = {ep['id']: i for i, entries in enumerate(self.indici)
                        for _, ep in entries}
        self.file = self.out/'Dubbio.pdf'
        self.c = LibroCanvas(str(self.file), pagesize=(W,H), pageCompression=1,
                               initialFontName='Sans', pdfVersion=(1,6), invariant=1)
        self.c.setAuthor(self.data['autore'])
        self.c.setTitle(self.data['titolo'] + ' · ' + self.data['sottotitolo'])
        self.c.setSubject('Edizione del ' + self.data['edizione'])
        self.c.setCreator('Dubbio')
        self.c._doc.Catalog.Lang = pdfdoc.PDFString('it-CH')
        self.c._doc.Catalog.setPageLayout('TwoPageRight')

    def text(self, x, y, s, font='Sans', size=12, color=K, align='left', tracking=0, tag='P', gap=False):
        length = width(s,font,size,tracking)
        x -= {'left':0, 'right':1, 'center':.5}[align]*length
        self.c.setFillColor(HexColor(color))
        t = self.c.beginText(x,H-y)
        t.setFont(font,size)
        t.setCharSpace(tracking)
        # Nei lettori che seguono i tag logici, le righe contigue si concatenano.
        t.textOut(s + (" " if gap else ""))
        with self.c.tag(tag):
            self.c.drawText(t)
        return length

    @decorazione
    def brand(self, x, y, size, center=False, ink=K):
        title = self.data['titolo'].removeprefix('Le avventure di ')
        track = -.054*size
        w = width(title,'Fraunces',size,track)
        if center:
            x -= (w+.208*size)*.5
        self.text(x,y,title,'Fraunces',size,ink,tracking=track)
        self.c.setFillColor(HexColor(R))
        self.c.circle(x+w+.109*size,H-y+.078*size,.084*size,stroke=0,fill=1)
        return w + .21*size

    @decorazione
    def rule(self, y, tone=LINE):
        self.c.setStrokeColor(HexColor(tone))
        self.c.setLineWidth(.75)
        self.c.line(M,H-y,W-M,H-y)

    def bookmark(self, key, label, depth=0):
        self.c.bookmarkPage(key, fit="Fit")
        self.c.addOutlineEntry(label,key,level=depth,closed=False)

    def picture(self, file, x, y, w, h, alt='', transcript=False):
        path = (self.out/file).resolve()
        if self.out not in path.parents or not path.is_file():
            raise ValueError('Illustrazione mancante: ' + str(file))
        # Le risorse dipendono dai pixel, mai dal percorso locale del progetto.
        image = ImageReader(str(path))
        iw,ih = image.getSize()
        k = min(w/iw,h/ih)
        x += (w-iw*k)*.5
        y += (h-ih*k)*.5
        if transcript and not alt.strip():
            raise ValueError('Manca la trascrizione della striscia ' + str(file))
        with self.c.tag('Figure' if alt else 'Artifact', alt):
            self.c.drawImage(image,x,H-y-ih*k,iw*k,ih*k)
            if transcript:
                # Un'unica figura accessibile. Il livello testuale permette anche
                # copia e ricerca nei lettori che ignorano il testo alternativo.
                lines = wrap(alt, 'Sans', 12, iw*k-24)
                if 16*len(lines) > ih*k-24:
                    raise ValueError('Trascrizione troppo lunga per ' + str(file))
                self.c.saveState()
                t = self.c.beginText(x+12,H-y-24)
                t.setTextRenderMode(3)
                t.setFont('Sans',12,leading=16)
                t.setCharSpace(0)
                for line in lines:
                    t.textLine(line+" ")
                self.c.drawText(t)
                self.c.restoreState()

    def web_link(self, x, y, url, label, align='center', color='#b52920', size=13.2):
        with self.c.tag('Link', label):
            length = self.text(x,y,label,'SansB',size,color,align)
            left = x - length*{'center':.5, 'left':0, 'right':1}[align]
            self.c.setStrokeColor(HexColor(color))
            self.c.setLineWidth(.7)
            self.c.line(left,H-y-3,left+length,H-y-3)
            self.c.linkURL(url,(left-7,H-y-14,left+length+7,H-y+21),relative=0,thickness=0)

    def cover(self):
        self.bookmark('cover','Copertina')
        has_prefix = self.data['titolo'].startswith('Le avventure di ')
        self.text(W/2,50 if has_prefix else 74,self.data['autore'].upper(),'SansB',15,K,'center',3.1)
        with self.c.tag('H1'):
            if has_prefix:
                self.text(W/2,109,'Le avventure di','Fine',37,K,'center',-.8,gap=True)
            self.brand(W/2,238,147,True)
        sub = self.data['sottotitolo']
        self.text(W/2,285,sub,'Fine',fit(sub,'Fine',24,W-2*M),K,'center')
        self.picture(self.data.get('copertina') or self.stories[0]['illustrazione'],
                     16,323,W-32,481,'Dubbio, il gatto nero della rubrica.')
        self.web_link(W/2,847,SITE,'Leggi sul sito')
        self.text(W/2,883,('Edizione del '+self.data['edizione']).upper(),'SansB',10.7,GRAY,'center',1.8)
        self.c.showPage()

    def link_piede(self, left, right, url, label):
        """Rimando discreto con freccia disegnata e area attiva più larga."""
        y = H-29
        with self.c.tag('Link', label):
            self.text(left,y,label,'Sans',10.8,FADE)
            self.c.saveState()
            self.c.setStrokeColor(HexColor(FADE))
            self.c.setLineWidth(.82)
            self.c.setLineCap(1)
            self.c.setLineJoin(1)
            self.c.line(right-6,29.5,right,35.5)
            p = self.c.beginPath()
            p.moveTo(right-5,35.5)
            p.lineTo(right,35.5)
            p.lineTo(right,30.5)
            self.c.drawPath(p)
            self.c.restoreState()
            self.c.linkURL(url,(left-8,14,right+8,50),relative=0,thickness=0)

    def running(self, ep, opening=False, comic=False):
        with self.c.tag('Artifact'):
            self.c.setFillColor(HexColor(PAPER))
            self.c.rect(0,0,W,H,fill=1,stroke=0)
        if not opening:
            self.brand(M,49,21,ink=INK)
            prefix = 'La striscia' if comic else puntata(ep)
            label = (prefix + '    /    ' + titolo(ep)).upper()
            size = fit(label,'SansB',9.3,W-2*M-100,.85)
            self.text(W-M,47,label,'SansB',size,FADE,'right',.85,tag='H3' if comic else 'Artifact')

    def footer(self, ep, comic=False):
        key = ep['id']
        page = self.c.getPageNumber()
        right = page%2
        x = W-M if right else M
        y = H-29
        self.text(x,y,str(page),'Fraunces',13,INK,'right' if right else 'left',tag='Artifact')
        index_x = x-50 if right else x+50
        def indice():
            with self.c.tag('Link', 'Indice'):
                self.text(index_x,y,'Indice','Sans',10.8,FADE,'center')
                self.c.linkRect('Indice','index'+str(self.rimandi[key]),
                                (index_x-25,14,index_x+25,50),relative=0,thickness=0)

        # Rimandi in ordine di lettura. Le bozze conservano solo la navigazione
        # interna, perché ancora prive di una pagina raggiungibile sul sito.
        links = []
        if (ep['numero'], key) in self.pubblicate:
            url = SITE + key + '.html'
            if comic:
                links.append((url+'#trascrizione-striscia','Leggi la striscia in testo'))
                links.append((url,'Racconto e corto' if ep.get('video') else 'Racconto'))
                if ep.get('lettori'):
                    links.append((url+'#lettori','Con i lettori'))
            else:
                links.append((url+'#testo','Sul sito'))
                if ep.get('link'):
                    links.append((ep['link'],'LinkedIn'))
        edge = W-M-104 if right else W-M
        positions = []
        for url,label in reversed(links):
            left = edge - width(label,'Sans',10.8) - 12
            if left < (M if right else index_x+42):
                raise ValueError('Rimandi a piè di pagina troppo lunghi per ' + key)
            positions.append((left,edge,url,label))
            edge = left-25
        if not right:
            indice()
        for position in reversed(positions):
            self.link_piede(*position)
        if right:
            indice()

    def heading(self, ep, illustration=True):
        self.running(ep, opening=True)
        label = 'PUNTATA ' + str(ep['numero']).zfill(2)
        w = self.text(M,40,label,'SansB',10.1,PENCIL,tracking=1.6)
        with self.c.tag('Artifact'):
            self.c.setFillColor(HexColor('#a89883'))
            self.c.circle(M+w+12,H-36.5,1.15,fill=1,stroke=0)
        self.text(M+w+24,40,ep['data'].upper(),'Sans',9.3,FADE,tracking=1.0)
        title = titolo(ep)
        measure = W-2*M-(134 if illustration else 0)
        size = fit(title,'Fraunces',41,measure,-1.25)
        t = self.c.beginText(M-1,H-84)
        t.setFont('Fraunces',size)
        t.setCharSpace(-1.25)
        t.setFillColor(HexColor(INK))
        if title.endswith(('?', '.', '!')):
            t.textOut(title[:-1])
            t.setFillColor(HexColor(PENCIL))
            t.textOut(title[-1])
        else:
            t.textOut(title)
        with self.c.tag('H2'):
            self.c.drawText(t)
        sub = titolo_racconto(ep)
        self.text(M,112,sub,'Caveat',fit(sub,'Caveat',24,measure),INK,tag='H3')
        if illustration:
            self.c.saveState()
            self.c.setBlendMode('Multiply')
            self.picture(ep['illustrazione'],W-M-117,23,117,96,ep.get('alt',''))
            self.c.restoreState()

    @decorazione
    def impronta(self, x, y):
        """Un piccolo segno tipografico alla fine del racconto."""
        self.c.saveState()
        self.c.translate(x,H-y)
        self.c.rotate(-17)
        self.c.setFillColor(HexColor(INK))
        p = self.c.beginPath()
        p.moveTo(-6,-3)
        p.curveTo(-6,-1,-2.7,3,0,3)
        p.curveTo(2.7,3,6,-1,6,-3)
        p.curveTo(6,-6,3,-5.7,0,-5)
        p.curveTo(-3,-5.7,-6,-6,-6,-3)
        self.c.drawPath(p,fill=1,stroke=0)
        for dx,dy,r in ((-6.5,3,27),(-2.6,7,12),(2.6,7,-12),(6.5,3,-27)):
            self.c.saveState()
            self.c.translate(dx,dy)
            self.c.rotate(r)
            self.c.ellipse(-1.7,-2.45,1.7,2.45,fill=1,stroke=0)
            self.c.restoreState()
        self.c.restoreState()

    def article(self, ep):
        key = ep['id']
        self.c.bookmarkPage('puntata-'+key, fit='Fit')
        if key in self.aperture:
            self.c.bookmarkPage('capitolo'+str(self.aperture[key]), fit='Fit')
        parts = self.fogli[key]
        # Se ci sono due pagine (o un altro numero pari), un frontespizio
        # illustrato riallinea l’ultimo foglio del testo alla pagina sinistra.
        opener = len(parts)%2 == 0
        if opener:
            self.heading(ep, illustration=False)
            self.c.saveState()
            self.c.setBlendMode('Multiply')
            self.picture(ep['illustrazione'],M-10,194,W-2*M+20,608,ep.get('alt', ''))
            self.c.restoreState()
            self.footer(ep)
            self.c.showPage()
        self.c.bookmarkPage('racconto-'+key, fit='Fit')
        for i, lines in enumerate(parts):
            if not i and not opener:
                self.heading(ep)
            else:
                self.running(ep)
            y = CONT if i else FIRST
            if not i and opener:
                sub = titolo_racconto(ep)
                self.text(M,105,sub,'Fraunces',fit(sub,'Fraunces',33,W-2*M))
            pads = sum(line.pad for line in lines[1:])
            steps = len(lines)-1
            free = max(0,LAST-y-LEADING*steps-pads)
            # Prima la leggibilità, poi le pause. Non dilatare le storie brevi.
            ratio = min(1,free/max(1,4.3*steps+.98*pads))
            leading = LEADING+4.3*ratio
            first = True
            for _,rows in groupby(lines, key=lambda line: line.par):
                with self.c.tag('P'):
                    rows = list(rows)
                    for line in rows:
                        if not first:
                            y += leading + line.pad*(1+.98*ratio)
                        first = False
                        x = M+line.inset
                        length = self.text(x,y,line.text,line.face,line.size,INK,
                                           gap=line is not rows[-1])
                        if line.pad == END_GAP:
                            self.impronta(x+length+24,y-5)
            if y > LAST+.01:
                raise ValueError('Testo fuori margine in ' + key)
            self.footer(ep)
            self.c.showPage()

    def comic(self, ep):
        self.c.bookmarkPage('striscia-'+ep['id'], fit='Fit')
        self.running(ep, comic=True)
        self.picture(ep['fumetto'],M-3,80,W-2*M+6,H-160,ep.get('descrizione',''),transcript=True)
        self.footer(ep,comic=True)
        self.c.showPage()

    def outline(self):
        # L’indice e i segnalibri sono tematici anche quando una nuova
        # puntata riprende un capitolo precedente.
        for i,(heading,group) in enumerate(self.gruppi):
            depth = int(bool(heading))
            if heading:
                self.c.addOutlineEntry(heading,'capitolo'+str(i))
            for ep in group:
                key = ep['id']
                self.c.addOutlineEntry(puntata(ep)+' · '+titolo(ep),'puntata-'+key,depth)
                self.c.addOutlineEntry(titolo_racconto(ep),'racconto-'+key,depth+1)
                self.c.addOutlineEntry('La striscia','striscia-'+key,depth+1)

    @decorazione
    def eyes(self,x,y):
        self.c.saveState()
        self.c.translate(x,H-y)
        for side in (-1,1):
            self.c.saveState()
            self.c.scale(side,1)
            p = self.c.beginPath()
            p.moveTo(4,-1)
            if side==1:
                p.curveTo(16,1,33,5,46,12)
            else:
                p.curveTo(13,20,42,20,46,4)
            p.curveTo(44,-17,12,-20,4,-1)
            p.close()
            self.c.setFillColor(HexColor(YELLOW))
            self.c.drawPath(p,stroke=0,fill=1)
            self.c.setFillColor(HexColor(K))
            self.c.ellipse(18,-10,25,3 if side==1 else 10,fill=1,stroke=0)
            self.c.restoreState()
        self.c.restoreState()

    def index_pages(self):
        # Ripeti il titolo del capitolo alle voltate, senza intestazioni orfane.
        pages, entries, used = [], [], 0
        for heading, group in self.gruppi:
            for k, ep in enumerate(group):
                label = heading if not k else ''
                if used + (40 if label else 0) + 64 > 608:
                    pages.append(entries)
                    entries, used, label = [], 0, heading
                entries.append((label,ep))
                used += (40 if label else 0) + 64
        pages.append(entries)
        return pages

    def index(self):
        parts = self.indici
        for j,entries in enumerate(parts):
            name = 'Indice' if not j else 'Indice · '+str(j+1)
            self.bookmark('index'+str(j),name,int(j>0))
            with self.c.tag("Artifact"):
                self.c.setFillColor(HexColor(K))
                self.c.rect(0,0,W,H,stroke=0,fill=1)
            self.text(M,103,'Indice','Fraunces',47,WHITE,tracking=-1.2,tag='H2')
            self.text(W-M,100,self.data['edizione'].upper(),'SansB',10.7,WHITE,'right',1.2)
            y=127
            for heading,ep in entries:
                if heading:
                    cap = heading.upper()
                    self.text(M,y+25,cap,'SansB',fit(cap,'SansB',11.5,W-2*M,1.08),YELLOW,tracking=1.08,tag='H3')
                    y+=40
                self.rule(y,'#585757')
                label = titolo(ep)
                sub = titolo_racconto(ep)
                page = str(self.pagine[ep['id']][0])
                with self.c.tag('Link', f'{puntata(ep)} · {label} · {sub}, pagina {page}'):
                    self.text(M,y+29,str(ep['numero']).zfill(2),'SansB',12.4,YELLOW,tracking=.7,gap=True)
                    size = fit(label,'Fraunces',21,W-2*M-86)
                    self.text(M+43,y+29,label,'Fraunces',size,WHITE,gap=True)
                    self.text(M+43,y+49,sub,'Fine',fit(sub,'Fine',14.8,W-2*M-86),'#cec8bd',gap=True)
                    self.text(W-M,y+29,page,'SansB',12.6,WHITE,'right')
                    self.c.linkRect(puntata(ep)+' · '+label,'puntata-'+ep['id'],
                                    (M,H-y-64,W-M,H-y),relative=0,thickness=0)
                y+=64
            self.rule(y,'#585757')
            if len(parts)>1:
                self.text(M+148,101,f'{j+1} / {len(parts)}','SansB',13,YELLOW)
                for offset, caption in [(-1, '‹ Precedente'), (1, 'Successivo ›')]:
                    if 0 <= j+offset < len(parts):
                        x = M if offset < 0 else W-M
                        with self.c.tag('Link', caption):
                            length = self.text(x,807,caption,'SansB',13,WHITE,
                                               'left' if offset < 0 else 'right')
                            left = x if offset < 0 else x-length
                            self.c.linkRect(caption,'index'+str(j+offset),
                                            (left-4,H-819,left+length+4,H-786),relative=0,thickness=0)

            if j+1 == len(parts):
                ep=self.stories[-1]
                body = ep.get('racconto') or ep['testo']
                quote = self.data.get('citazione') or ep.get('citazione') or next(
                    (p for p in body if p.startswith(('Mi ero preoccupato di chi', 'I figli sono un dono.'))), ep.get('domanda'))
                if quote and y<492:
                    size=38
                    while size>=23:
                        lines=[line for phrase in re.split(r'(?<=[.!?])\s+',quote)
                               for line in wrap(phrase,'Fraunces',size,W-2*M-10)]
                        if len(lines)*size*1.19+90 < 760-y:
                            break
                        size-=1
                    if size>=23:
                        qy=(y+760-len(lines)*size*1.19)/2 + 57
                        with self.c.tag('BlockQuote'):
                            self.text(M-2,qy+21,'“','Fraunces',86,'#ef4536')
                            for line in lines:
                                qy+=size*1.19
                                self.text(M,qy,line,'Fraunces',size,WHITE,tracking=-.7,gap=True)
            self.eyes(W/2,800)
            self.web_link(W/2,H-55,SITE,'Vai al sito',color=YELLOW,size=14)
            self.brand(M,H-55,26,False,WHITE)
            self.text(W-M,H-57,self.data['autore'],'SansB',13.4,WHITE,'right')
            self.c.showPage()

    def generate(self):
        self.cover()
        for ep in self.stories:
            self.article(ep)
            self.comic(ep)
        self.outline()
        self.index()
        self.c.save()
        return self.file


if __name__ == '__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('root', type=Path, nargs='?', default=Path(__file__).resolve().parent)
    print(Libro(args.parse_args().root).generate())
