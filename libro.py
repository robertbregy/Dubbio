#!/usr/bin/env python3
"""Genera il libro di Dubbio da puntate.json. Dipendenza: reportlab >= 4."""
from io import BytesIO
from pathlib import Path
from serie import indice, puntata
from typing import NamedTuple
import argparse
import json
import math
import re
import struct
import zlib
from reportlab import rl_config
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics, pdfdoc
from reportlab.pdfbase.ttfonts import TTFont, TTFontMaker

rl_config.useA85 = 0  # Mantiene i JPEG originali, senza ricodifica.
SITE = "https://robertbregy.github.io/Dubbio/"
W, H, M = 612, 936, 55
BODY, FIRST, CONT, LAST = 14, 182, 98, H-84
K, R, GRAY = "#181819", "#d83124", "#504E4B"
WHITE, LINE, YELLOW = "#ffffff", "#cecec9", "#ffbb29"
PREFISSO = "Le DISavventure di "
FILES = {
    "Fraunces": "fraunces/Fraunces_700Bold.ttf",
    "Fine": "fraunces/Fraunces_400Regular.ttf",
    "Sans": "dm-sans/DMSans_400Regular.ttf",
    "SansB": "dm-sans/DMSans_700Bold.ttf",
    "Lora": "lora/Lora_400Regular.ttf",
    "LoraB": "lora/Lora_700Bold.ttf",
}


def registra_caratteri(directory):
    for face, file in FILES.items():
        pdfmetrics.registerFont(TTFont(face, str(directory/file)))
    # Lo stesso Caveat del sito. Ricomponi in memoria le tabelle TrueType
    # del WOFF 1 già distribuito, senza installare o duplicare il carattere.
    if 'CaveatB' not in pdfmetrics.getRegisteredFontNames():
        woff = (directory/'caveat/Caveat-Bold.woff').read_bytes()
        if not woff.startswith(b'wOFF\x00\x01\x00\x00'):
            raise ValueError('Caveat deve essere in formato WOFF 1 TrueType')
        ttf = TTFontMaker()
        for i in range(struct.unpack_from('>H', woff, 12)[0]):
            tag, pos, n, original = struct.unpack_from('>4sIII', woff, 44+20*i)
            block = woff[pos:pos+n]
            ttf.add(tag.decode('ascii'), zlib.decompress(block) if n < original else block)
        pdfmetrics.registerFont(TTFont('CaveatB', BytesIO(ttf.makeStream())))


def width(s, face, size, tracking=0):
    return pdfmetrics.stringWidth(s, face, size) + (len(s)-1) * tracking


def fit(s, face, size, width_max, tracking=0):
    base = width(s, face, size)
    return min(size, size * (width_max-(len(s)-1)*tracking) / max(1,base))


def wrap(text, font, size, measure):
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


class Riga(NamedTuple):
    text: str
    face: str
    pad: float      # Spazio di paragrafo prima della riga
    penalty: int    # Costo del cambio pagina prima della riga


def impagina(ep):
    # Corpo costante. La prosecuzione mantiene i paragrafi e le battute
    # possibilmente uniti, anche con un testo più lungo di una doppia pagina.
    body = ep.get('racconto') or ep['testo']
    lines = []
    previous_dialogue = False
    for p in body:
        dialogue = p.lstrip().startswith('«')
        exchange = dialogue and previous_dialogue
        previous_dialogue = dialogue
        emphasis = p.strip() in (ep.get('citazione', ep.get('domanda', '')).strip(),
                                 'L’ho chiamato Dubbio.')
        face = 'LoraB' if emphasis else 'Lora'
        paragraph = wrap(p, face, BODY, W-2*M)
        for j, line in enumerate(paragraph):
            if j == 0:
                lines.append(Riga(line, face, .35 if exchange else 1, 6 if exchange else 0))
            else:
                orphan = j == 1 or j == len(paragraph)-1
                lines.append(Riga(line, face, 0, 1600 if orphan else 125))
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
                used += 17.5 + 1.5 * lines[hi-1].pad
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
        if not self.stories:
            raise ValueError('Aggiungere almeno una puntata prima di stampare.')
        registra_caratteri(self.out/'font')
        self.gruppi = indice(self.data)
        self.capitoli = {ep['id']: label for label, gruppo in self.gruppi for ep in gruppo}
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
        self.c = canvas.Canvas(str(self.file), pagesize=(W,H), pageCompression=1,
                               initialFontName='Sans', pdfVersion=(1,6), invariant=1)
        self.c.setAuthor(self.data['autore'])
        self.c.setTitle(self.nome_serie() + ' · ' + self.data['sottotitolo'])
        self.c.setSubject('Edizione del ' + self.data['edizione'])
        self.c.setCreator('Dubbio')
        self.c._doc.Catalog.Lang = pdfdoc.PDFString('it-CH')
        self.c._doc.Catalog.setPageLayout('TwoPageRight')

    def text(self, x, y, s, font='Sans', size=12, color=K, align='left', tracking=0):
        length = width(s,font,size,tracking)
        x -= {'left':0, 'right':1, 'center':.5}[align]*length
        self.c.setFillColor(HexColor(color))
        t = self.c.beginText(x,H-y)
        t.setFont(font,size)
        t.setCharSpace(tracking)
        t.textOut(s)
        self.c.drawText(t)
        return length

    def nome_serie(self):
        return self.data['titolo'].replace('Le avventure di ', PREFISSO, 1)

    def prefisso(self, x, y, font, size, tracking=0, center=False):
        # La correzione rossa entra nella parola, senza spazi dopo la S.
        left, right = 'Le ', 'avventure di'
        pen = size * 1.3
        advance = width('DIS','CaveatB',pen,-.02*pen)
        a = width(left,font,size,tracking)
        if center:
            x -= (a + advance + width(right,font,size,tracking))/2
        self.text(x,y,left,font,size,K,tracking=tracking)
        self.c.saveState()
        self.c.translate(x+a,H-y-size*.07)
        self.c.rotate(4.5)
        self.text(0,H,'DIS','CaveatB',pen,R,tracking=-.02*pen)
        self.c.restoreState()
        self.text(x+a+advance,y,right,font,size,K,tracking=tracking)

    def brand(self, x, y, size, center=False, ink=K):
        title = self.nome_serie().removeprefix(PREFISSO)
        track = -.054*size
        w = width(title,'Fraunces',size,track)
        if center:
            x -= (w+.208*size)*.5
        self.text(x,y,title,'Fraunces',size,ink,tracking=track)
        self.c.setFillColor(HexColor(R))
        self.c.circle(x+w+.109*size,H-y+.078*size,.084*size,stroke=0,fill=1)
        return w + .21*size

    def rule(self, y, tone=LINE):
        self.c.setStrokeColor(HexColor(tone))
        self.c.setLineWidth(.75)
        self.c.line(M,H-y,W-M,H-y)

    def bookmark(self, key, label, depth=0):
        self.c.bookmarkPage(key, fit="Fit")
        self.c.addOutlineEntry(label,key,level=depth,closed=False)

    def picture(self, file, x, y, w, h, alt=''):
        path = (self.out/file).resolve()
        if self.out not in path.parents or not path.is_file():
            raise ValueError('Illustrazione mancante: ' + str(file))
        iw,ih = ImageReader(str(path)).getSize()
        k = min(w/iw,h/ih)
        x += (w-iw*k)*.5
        y += (h-ih*k)*.5
        if alt:
            self.c.addLiteral('/Figure << /Alt <FEFF' + alt.encode('utf-16be').hex() + '> >> BDC')
        self.c.drawImage(str(path),x,H-y-ih*k,iw*k,ih*k)
        if alt:
            self.c.addLiteral('EMC')

    def web_link(self, x, y, url, label, align='center', color='#b52920', size=13.2):
        length = self.text(x,y,label,'SansB',size,color,align)
        left = x - length*{'center':.5, 'left':0, 'right':1}[align]
        self.c.setStrokeColor(HexColor(color))
        self.c.setLineWidth(.7)
        self.c.line(left,H-y-3,left+length,H-y-3)
        self.c.linkURL(url,(left-7,H-y-14,left+length+7,H-y+21),relative=0,thickness=0)

    def cover(self):
        self.bookmark('cover','Copertina')
        has_prefix = self.nome_serie().startswith(PREFISSO)
        self.text(W/2,50 if has_prefix else 74,self.data['autore'].upper(),'SansB',15,K,'center',3.1)
        if has_prefix:
            self.prefisso(W/2,109,'Fine',37,-.8,center=True)
        self.brand(W/2,238,147,True)
        sub = self.data['sottotitolo']
        self.text(W/2,285,sub,'Fine',fit(sub,'Fine',24,W-2*M),K,'center')
        self.picture(self.data.get('copertina') or self.stories[0]['illustrazione'],
                     16,323,W-32,481,'Dubbio, il gatto nero della rubrica.')
        self.web_link(W/2,847,SITE,'Leggi sul sito')
        self.text(W/2,883,('Edizione del '+self.data['edizione']).upper(),'SansB',10.7,GRAY,'center',1.8)
        self.c.showPage()

    def running(self, ep, opening=False, comic=False):
        self.brand(M,45,22)
        key = ep['id']
        label = self.capitoli[key] if opening else ''
        if not label:
            label = puntata(ep) + '   /   ' + titolo(ep)
        label = label.upper()
        size = fit(label,'SansB',10.2,W-2*M-105,.95)
        self.text(W-M,43,label,'SansB',size,GRAY,'right',.95)
        self.rule(60)
        self.rule(H-60)
        page = self.c.getPageNumber()
        right = page % 2 == 1
        self.text(W-M if right else M,H-34,str(page),'SansB',12,K,'right' if right else 'left')
        url = SITE + key + '.html'
        x = W-135 if right else 135
        self.text(x,H-34,'Indice','SansB',13,GRAY,'center')
        self.c.linkRect('Indice','index'+str(self.rimandi[key]),(x-32,17,x+32,53),relative=0,thickness=0)
        if comic:
            self.web_link(M,H-34,url,'Racconto e corto' if ep.get('video') else 'Racconto','left')
            if ep.get('link') or ep.get('lettori'):
                self.web_link(W/2,H-34,url+'#lettori','Con i lettori',color=GRAY)
        else:
            self.web_link(W/2,H-34,url+'#testo','Leggi sul sito')
            if ep.get('link'):
                self.web_link(M if right else W-M,H-34,ep['link'],'Post su LinkedIn',
                              'left' if right else 'right',GRAY,12.5)

    def heading(self, ep):
        self.running(ep, opening=True)
        self.text(M,88,puntata(ep).upper(),'SansB',10.8,R,tracking=1.25)
        self.text(W-M,88,ep['data'].upper(),'SansB',10.3,GRAY,'right',1.2)
        title = titolo(ep)
        size = fit(title,'Fraunces',38,W-2*M,-.8)
        self.text(M-1,127,title,'Fraunces',size,tracking=-.8)
        sub = titolo_racconto(ep)
        self.text(M,152,sub,'Fine',fit(sub,'Fine',19,W-2*M),GRAY)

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
            self.heading(ep)
            self.picture(ep['illustrazione'],M-10,194,W-2*M+20,608,ep.get('alt', ''))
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
                self.text(M,133,sub,'Fraunces',fit(sub,'Fraunces',33,W-2*M))
            pads = sum(line.pad for line in lines[1:])
            steps = len(lines)-1
            free = LAST - y - 17.5*steps - 1.5*pads
            # La pagina può respirare un poco di più se lo spazio lo consente.
            ratio = min(1, max(0,free)/max(1,3.8*steps + 5.5*pads))
            leading, gap = 17.5+3.8*ratio, 1.5+5.5*ratio
            for j,line in enumerate(lines):
                if j:
                    y += leading + gap*line.pad
                self.text(M,y,line.text,line.face,BODY,R if line.face == 'LoraB' else K)
            if y > LAST+.01:
                raise ValueError('Testo fuori margine in ' + key)
            self.c.showPage()

    def comic(self, ep):
        self.c.bookmarkPage('striscia-'+ep['id'], fit='Fit')
        self.running(ep, comic=True)
        self.picture(ep['fumetto'],M-3,80,W-2*M+6,H-160,ep.get('descrizione',''))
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
            self.c.setFillColor(HexColor(K))
            self.c.rect(0,0,W,H,stroke=0,fill=1)
            self.text(M,103,'Indice','Fraunces',47,WHITE,tracking=-1.2)
            self.text(W-M,100,self.data['edizione'].upper(),'SansB',10.7,WHITE,'right',1.2)
            y=127
            for heading,ep in entries:
                if heading:
                    cap = heading.upper()
                    self.text(M,y+25,cap,'SansB',fit(cap,'SansB',11.5,W-2*M,1.08),YELLOW,tracking=1.08)
                    y+=40
                self.rule(y,'#585757')
                self.text(M,y+29,str(ep['numero']).zfill(2),'SansB',12.4,YELLOW,tracking=.7)
                label = titolo(ep)
                size = fit(label,'Fraunces',21,W-2*M-86)
                self.text(M+43,y+29,label,'Fraunces',size,WHITE)
                sub = titolo_racconto(ep)
                self.text(M+43,y+49,sub,'Fine',fit(sub,'Fine',14.8,W-2*M-86),'#cec8bd')
                self.text(W-M,y+29,str(self.pagine[ep['id']][0]),'SansB',12.6,WHITE,'right')
                self.c.linkRect(puntata(ep)+' · '+label,'puntata-'+ep['id'],
                                (M,H-y-64,W-M,H-y),relative=0,thickness=0)
                y+=64
            self.rule(y,'#585757')
            if len(parts)>1:
                self.text(M+148,101,f'{j+1} / {len(parts)}','SansB',13,YELLOW)
                for offset, caption in [(-1, '‹ Precedente'), (1, 'Successivo ›')]:
                    if 0 <= j+offset < len(parts):
                        x = M if offset < 0 else W-M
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
                        self.text(M-2,qy+21,'“','Fraunces',86,'#ef4536')
                        for line in lines:
                            qy+=size*1.19
                            self.text(M,qy,line,'Fraunces',size,WHITE,tracking=-.7)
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
