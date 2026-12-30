#!/usr/bin/env python3
"""Genera il libro di Dubbio da puntate.json. Dipendenza: reportlab >= 4."""
from pathlib import Path
import argparse
import json
import math
import re
from reportlab import rl_config
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics, pdfdoc
from reportlab.pdfbase.ttfonts import TTFont

rl_config.useA85 = 0  # Mantiene i JPEG originali, senza ricodifica.
SITE = "https://robertbregy.github.io/Dubbio/"
W, H, M = 612, 936, 55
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


def chapter_title(ep):
    return ep.get('capitolo') or ep['titolo']


def chapter_label(ep):
    n = str(ep['numero'])
    if not ep.get('racconto'):
        return 'Puntata ' + n
    return 'Capitolo ' + {'0':'zero','1':'uno'}.get(n,n)


class Libro:
    def __init__(self, root):
        self.data = json.loads((root/'puntate.json').read_text(encoding='utf-8'))
        self.out = (root/'dist').resolve()
        self.stories = self.data['puntate']
        if not self.stories:
            raise ValueError('Aggiungere almeno una puntata prima di stampare.')
        for face,path in FILES.items():
            pdfmetrics.registerFont(TTFont(face,str(self.out/'font'/path)))
        self.file = self.out/'Dubbio.pdf'
        self.c = canvas.Canvas(str(self.file), pagesize=(W,H), pageCompression=1,
                               initialFontName='Sans', pdfVersion=(1,6), invariant=1)
        self.c.setAuthor(self.data['autore'])
        self.c.setTitle(self.data['titolo'] + ' · ' + self.data['sottotitolo'])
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
        has_prefix = self.data['titolo'].startswith('Le avventure di ')
        self.text(W/2,50 if has_prefix else 74,self.data['autore'].upper(),'SansB',15,K,'center',3.1)
        if has_prefix:
            self.text(W/2,109,'Le avventure di','Fine',37,K,'center',-.8)
        self.brand(W/2,238,147,True)
        sub = self.data['sottotitolo']
        self.text(W/2,285,sub,'Fine',fit(sub,'Fine',24,W-2*M),K,'center')
        self.picture(self.data.get('copertina') or self.stories[0]['illustrazione'],
                     16,323,W-32,481,'Dubbio, il gatto nero della rubrica.')
        self.web_link(W/2,847,SITE,'Leggi sul sito')
        self.text(W/2,883,('Edizione del '+self.data['edizione']).upper(),'SansB',10.7,GRAY,'center',1.8)
        self.c.showPage()

    def running(self, ep, comic=False):
        self.brand(M,45,22)
        self.text(W-M,43,(chapter_label(ep)+'   /   '+ep['tema']).upper(),
                  'SansB',10.2,GRAY,'right',1.05)
        self.rule(60)
        self.rule(H-60)
        page = self.c.getPageNumber()
        self.text(W-M if comic else M,H-34,str(page),'SansB',12,K,'right' if comic else 'left')
        url = SITE + ep['id'] + '.html'
        x = W-135 if comic else 135
        self.text(x,H-34,'Indice','SansB',13,GRAY,'center')
        self.c.linkRect('Indice','index',(x-32,17,x+32,53),relative=0,thickness=0)
        if comic:
            self.web_link(M,H-34,url,'Capitolo e corto','left')
            self.web_link(W/2,H-34,url+'#lettori','I vostri dubbi',color=GRAY)
        else:
            self.web_link(W/2,H-34,url+'#testo','Leggi sul sito')
            if ep.get('link'):
                self.web_link(W-M,H-34,ep['link'],'Post su LinkedIn','right',GRAY,12.5)

    def article(self, ep, seq):
        self.bookmark('chapter'+str(seq),chapter_label(ep)+' · '+chapter_title(ep))
        self.running(ep)
        self.text(M,93,ep['data'].upper(),'SansB',10.7,R,tracking=1.25)
        title=chapter_title(ep)
        sz=max(29,fit(title,'Fraunces',40,W-2*M,-.9))
        titlelines=wrap(title,'Fraunces',sz,W-2*M+min(len(title)-1,22)*.9)
        if width(title,'Fraunces',sz,-.9) <= W-2*M+.01:
            titlelines=[title]
        for j,line in enumerate(titlelines):
            self.text(M-1.4,140+j*sz*1.1,line,'Fraunces',sz,tracking=-.9)
        top=163+(len(titlelines)-1)*sz*1.1
        target=H-85-top
        body=ep.get('racconto') or ep['testo']
        if not body:
            raise ValueError('Puntata senza testo')
        # Le battute consecutive si leggono come un solo scambio.
        dialogue = [p.lstrip().startswith('«') for p in body]
        spaces = [0] + [.35 if dialogue[j] and dialogue[j-1] else 1
                          for j in range(1, len(body))]
        for step in range(164 if ep.get('racconto') else 148,89,-1):
            size=step/10
            paragraphs=[]
            for i,p in enumerate(body):
                emphasis=p.strip() in (ep.get('citazione',ep.get('domanda','')).strip(), 'L’ho chiamato Dubbio.')
                face='LoraB' if emphasis else 'Lora'
                paragraphs.append((wrap(p,face,size,W-2*M),face,R if emphasis else K))
            count = sum(len(lines) for lines,face,ink in paragraphs)
            gap = sum(spaces)
            if count*size*1.29 + gap*size*.46 <= target:
                break
        else:
            raise ValueError(f"Il testo della puntata {ep['numero']} è troppo lungo per una pagina.")
        leading=min(size*1.51,target/(count+gap*.36))
        pspace=min(size*.76,(target-leading*count)/max(1,gap))
        y=top+size
        for pad,(lines,face,tone) in zip(spaces, paragraphs):
            y+=pspace*pad
            for line in lines:
                self.text(M,y,line,face,size,tone)
                y+=leading
        if y-leading > H-83:
            raise ValueError('Il testo della puntata eccede lo spazio previsto.')
        self.c.showPage()

    def comic(self, ep, seq):
        self.bookmark('comic'+str(seq),'Il fumetto',1)
        self.running(ep,True)
        self.picture(ep['fumetto'],M-3,80,W-2*M+6,H-160,ep.get('descrizione',''))
        self.c.showPage()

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

    def index(self):
        page_size=15
        parts=[self.stories[j:j+page_size] for j in range(0,len(self.stories),page_size)]
        for j,entries in enumerate(parts):
            self.bookmark('index'+(str(j) if j else ''),'Indice' if not j else 'Indice · '+str(j+1))
            self.c.setFillColor(HexColor(K))
            self.c.rect(0,0,W,H,stroke=0,fill=1)
            self.text(M,103,'Indice','Fraunces',47,WHITE,tracking=-1.2)
            self.text(W-M,100,self.data['edizione'].upper(),'SansB',10.7,WHITE,'right',1.2)
            y=141
            for k,ep in enumerate(entries):
                i=j*page_size+k
                self.rule(y,'#585757')
                self.text(M,y+26,str(ep['numero']).zfill(2),'SansB',11.8,YELLOW,tracking=.75)
                label=chapter_title(ep)
                size=fit(label,'Fine',18,W-2*M-85)
                self.text(M+43,y+27,label,'Fine',size,WHITE)
                self.text(W-M,y+26,str(i*2+2),'SansB',12.6,WHITE,'right')
                self.c.linkRect(label,'chapter'+str(i),(M,H-y-42,W-M,H-y),relative=0,thickness=0)
                y+=42
            self.rule(y,'#585757')
            if j+1 == len(parts):
                ep=entries[-1]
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
        for i,ep in enumerate(self.stories):
            self.article(ep,i)
            self.comic(ep,i)
        self.index()
        self.c.save()
        return self.file


if __name__ == '__main__':
    args=argparse.ArgumentParser(description=__doc__)
    args.add_argument('root', type=Path, nargs='?', default=Path(__file__).resolve().parent)
    print(Libro(args.parse_args().root).generate())
