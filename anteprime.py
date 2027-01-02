"""Impagina le anteprime social con i caratteri e le illustrazioni del libro."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from pdf_accessibile import LibroCanvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from libro import Libro, FILES, fit, width, K, R, GRAY
from serie import puntata

class Scheda(Libro):
    def __init__(self, directory, data, pdf):
        self.data = data
        self.out = directory.resolve()
        for face, file in FILES.items():
            pdfmetrics.registerFont(TTFont(face,str(self.out/'font'/file)))
        self.c = LibroCanvas(str(pdf), pagesize=(1200,630), invariant=1)
        # Libro.text usa lo stesso riferimento verticale per tutte le edizioni.
        from libro import H
        self.c.translate(0,630-H)

    def page(self, ep):
        from libro import H
        self.c.setFillColor(HexColor('#fcfbf8'))
        self.c.rect(0,H-630,1200,630,fill=1,stroke=0)
        x=68
        self.text(x,75,'Le avventure di','SansB',21,tracking=.7)
        self.brand(x-1,130,58)
        lines=ep['apertura'].splitlines()
        sz=min(fit(line,'Fraunces',112,529,-4) for line in lines)
        for i,line in enumerate(lines):
            y=343+(i-(len(lines)-1)/2)*sz
            accent=line.endswith(('.', '?'))
            body=line[:-1] if accent else line
            size=self.text(x-4,y,body,'Fraunces',sz,K,tracking=-4)
            if accent:
                self.text(x-4+size,y,line[-1],'Fraunces',sz,R)
        self.text(x,506,puntata(ep).upper(),'SansB',22,'#bf291c',tracking=1.95)
        self.text(x,555,self.data['autore'],'Lora',30,GRAY)
        self.c.saveState()
        self.c.setBlendMode('Multiply')
        self.picture(ep['illustrazione'],590,30,596,570,ep.get('alt',''))
        self.c.restoreState()
        self.c.showPage()

    def raccolta(self, frames):
        from libro import H
        self.c.setFillColor(HexColor('#fcfbf8'))
        self.c.rect(0,H-630,1200,630,fill=1,stroke=0)
        self.text(68,108,'LE VIGNETTE','SansB',24,'#bf291c',tracking=2.2)
        self.text(62,292,'I dubbi','Fraunces',107,K,tracking=-4)
        x=self.text(62,397,'di Dubbio','Fraunces',102,K,tracking=-4)
        self.text(62+x,397,'.','Fraunces',102,R)
        self.text(68,542,self.data['autore'],'Lora',31,GRAY)
        for frame,(cx,cy,angle) in reversed(list(zip(frames,[(878,344,-3),(945,298,-14),(799,298,12)]))):
            self.c.saveState()
            self.c.translate(cx,H-cy)
            self.c.rotate(angle)
            self.c.setFillColor(HexColor('#ffffff'))
            self.c.setStrokeColor(HexColor('#dcd6cb'))
            self.c.rect(-184,-228,368,456,fill=1,stroke=1)
            self.c.drawImage(str(self.out/'media'/f'battuta-{frame}.jpg'),-176,-220,352,440)
            self.c.restoreState()
        self.c.showPage()

def genera(directory, data):
    with TemporaryDirectory() as tmp:
        for ep in data['puntate']:
            pdf=Path(tmp)/'card.pdf'
            page=Scheda(directory,data,pdf)
            page.page(ep)
            page.c.save()
            dest=directory/'media'/('anteprima-'+ep['id'])
            subprocess.run(['pdftoppm','-singlefile','-r','72','-jpeg','-jpegopt',
                            'quality=94,optimize=y',str(pdf),str(dest)],check=True)
        frames=[row[2] for ep in reversed(data['puntate']) for row in ep.get('dubbi',[])]
        if frames:
            pdf=Path(tmp)/'raccolta.pdf'
            raccolta=Scheda(directory,data,pdf)
            raccolta.raccolta(frames[:3])
            raccolta.c.save()
            subprocess.run(['pdftoppm','-singlefile','-r','72','-jpeg','-jpegopt',
                            'quality=94,optimize=y',str(pdf),str(directory/'media'/'raccolta')],check=True)
