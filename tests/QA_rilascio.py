"""Verifica in una cartella temporanea che i residui di un'anteprima fermino il rilascio."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from rilascio import attesi, registra, verifica_dist, verifica_impronte, verifica_uscite


def rifiuta(fn, motivo):
    try:
        fn()
    except ValueError as exc:
        if motivo not in str(exc):
            raise
    else:
        raise AssertionError(f'Accettato per errore: {motivo}')


eps = json.loads((root/'puntate.json').read_text(encoding='utf8'))['puntate']
verifica_uscite(eps)
bozza = [*eps, {**eps[-1], 'id':'esempio-privato', 'numero':len(eps), 'link':''}]
verifica_uscite(bozza, True)
rifiuta(lambda: verifica_uscite(bozza), 'uscite approvate')
bozza[-1]['link'] = 'https://example.org/post'
rifiuta(lambda: verifica_uscite(bozza), 'uscite approvate')
with TemporaryDirectory() as tmp:
    d = Path(tmp)/'dist'
    for nome in attesi(eps):
        f = d/nome
        f.parent.mkdir(parents=True,exist_ok=True)
        f.write_bytes(b'X')
    nomi = verifica_dist(d, eps)
    registra(d, nomi)
    verifica_impronte(d, nomi)
    for risorsa in ('Dubbio.pdf','media/raccolta.jpg',eps[-1]['video']):
        (d/risorsa).write_bytes(b'anteprima')
        for solo in (False, True):
            rifiuta(lambda: verifica_impronte(d, nomi, solo_risorse=solo), risorsa)
        (d/risorsa).write_bytes(b'X')
    verifica_impronte(d, nomi)
    for nome in ('media/prova.mp4','media/nascosto/foto.webp','.bozza','corto-prova.html'):
        f = d/nome
        f.parent.mkdir(parents=True,exist_ok=True)
        f.write_bytes(b'X')
        for prima in (True, False):
            rifiuta(lambda: verifica_dist(d, eps, prima=prima), nome)
        f.unlink()
    (d/'index.html').write_text('<html lang="it" data-anteprima>',encoding='utf8')
    rifiuta(lambda: verifica_dist(d, eps), 'altro ambiente')
    (d/'index.html').unlink()
    rifiuta(lambda: verifica_dist(d, eps), 'mancanti')
print('OK · Anteprima, uscita non autorizzata, extra anche senza link, sostituzioni e file mancanti respinti.')
