"""Struttura logica del libro. Usa gli oggetti PDF del generatore ReportLab 4."""
from contextlib import contextmanager
from functools import wraps
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase.pdfdoc import PDFArray, PDFDictionary, PDFString, LinkAnnotation


def decorazione(fn):
    """Esclude disegni ornamentali e testatine ripetute dall’ordine di lettura."""
    @wraps(fn)
    def draw(self, *args, **kwargs):
        with self.c.tag('Artifact'):
            return fn(self, *args, **kwargs)
    return draw


class LibroCanvas(Canvas):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setViewerPreference("DisplayDocTitle", "true")
        catalog = self._doc.Catalog
        catalog.MarkInfo = PDFDictionary(dict(Marked='true'))
        self._parents = PDFArray([])
        self._tree = catalog.StructTreeRoot = PDFDictionary(dict(
            Type='/StructTreeRoot', K=PDFArray([]),
            ParentTree=self._doc.Reference(PDFDictionary(dict(Nums=self._parents)))
        ))
        self._book = self._element('Document', self._tree)
        self._section = self._active = None

    def _element(self, role, parent):
        elem = PDFDictionary(dict(Type='/StructElem', S='/'+role,
                                  P=self._doc.Reference(parent), K=PDFArray([])))
        parent['K'].sequence.append(self._doc.Reference(elem))
        return elem

    def _parent(self, value):
        # Pagine e annotazioni condividono lo stesso spazio di chiavi.
        key = len(self._parents.sequence)//2
        self._parents.sequence.extend((key, value))
        self._tree['ParentTreeNextKey'] = key+1
        return key

    @contextmanager
    def tag(self, role, alt=''):
        # Un paragrafo o un rimando può comprendere più righe e caratteri diversi.
        if self._active is not None:
            yield
            return
        if role == 'Artifact':
            self._active = role
            self.addLiteral('/Artifact BMC')
        else:
            if self._section is None:
                self._section = self._element('Sect', self._book)
                self._ids = PDFArray([])
                self._page_key = self._parent(self._ids)
            elem = self._active = self._element(role, self._section)
            elem['Pg'] = self._doc.thisPageRef()
            if alt:
                elem['Alt'] = PDFString(alt, enc='utf-16-be')
            mcid = len(self._ids.sequence)
            elem['K'].sequence.append(mcid)
            self._ids.sequence.append(self._doc.Reference(elem))
            self.addLiteral(f'/{role} << /MCID {mcid} >> BDC')
        try:
            yield
        finally:
            self.addLiteral('EMC')
            self._active = None

    def _addAnnotation(self, annotation, name=None, addtopage=1):
        # Collega il testo del rimando alla sua area attiva in entrambe le direzioni.
        elem = self._active
        if not isinstance(elem, PDFDictionary) or elem['S'] != '/Link':
            raise ValueError('Rimando senza etichetta accessibile')
        if isinstance(annotation, LinkAnnotation):
            annotation = annotation.Dict()
        annotation['Contents'] = elem['Alt']
        annotation['P'] = self._doc.thisPageRef()
        annotation['StructParent'] = self._parent(self._doc.Reference(elem))
        super()._addAnnotation(annotation, name, addtopage)
        elem['K'].sequence.append(PDFDictionary(dict(
            Type='/OBJR', Pg=annotation['P'], Obj=self._doc.Reference(annotation))))

    def showPage(self):
        if self._section is None or self._active is not None:
            raise ValueError('Pagina priva di struttura o elemento rimasto aperto')
        super().showPage()
        page = self._doc.Pages.pages[-1]
        # Modifica solo questa pagina, senza toccare le impostazioni di altre stampe.
        page.__NoDefault__ = [*page.__NoDefault__, 'StructParents', 'Tabs']
        page.StructParents = self._page_key
        page.Tabs = '/S'
        self._section = None
