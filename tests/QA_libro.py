"""python3 tests/QA_libro.py · Collaudo del libro in una cartella temporanea."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import shutil
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from libro import BODY, M, W, Libro, titolo, titolo_racconto, width


def check(folder, data):
    (folder/'puntate.json').write_text(json.dumps(data), encoding='utf-8')
    book = Libro(folder)
    rendered = book.generate()
    subprocess.check_call([sys.executable, '-B', root/'tests/QA_accessibilita.py', folder])
    content = subprocess.check_output(
        ['pdftotext', '-layout', '-enc', 'UTF-8', str(rendered), '-'], text=True
    )
    pages = [' '.join(p.split()) for p in content.rstrip().split('\f')]
    assert BODY >= 14
    page = 2
    for ep in data['puntate']:
        first, strip = book.pagine[ep['id']]
        assert first == page and first%2 == 0 and strip%2 == 1
        assert titolo(ep) in pages[first-1] and titolo_racconto(ep) in pages[first-1]
        assert titolo(ep).upper() in pages[strip-1]
        assert ep['data'].upper() in pages[first-1]
        title = titolo(ep) + ' ' + str(first) + ' ' + titolo_racconto(ep)
        assert title in pages[-len(book.indici)+book.rimandi[ep['id']]], title
        body = ' '.join((ep.get('racconto') or ep['testo']))
        written = ' '.join(line.text for part in book.fogli[ep['id']] for line in part)
        assert written == ' '.join(body.split()), ep['id']
        for part in book.fogli[ep['id']]:
            for line in part:
                assert line.size >= 14
                assert line.inset + width(line.text,line.face,line.size) <= W-2*M+.01
        if len(book.fogli[ep['id']]) == 1:
            assert ' '.join(body.split()) in pages[first-1], ep['id']
        page = strip+1
    assert page-1+len(book.indici) == len(pages)
    for key, group in book.gruppi:
        i = book.rimandi[group[0]['id']]
        assert key.upper() in pages[-len(book.indici)+i]
    print(f'OK · {len(book.stories)} puntate, {len(pages)} pagine, {len(book.indici)} di indice')
    return book


with TemporaryDirectory() as scratch:
    folder = Path(scratch)
    shutil.copytree(root/'dist'/'font', folder/'dist'/'font')
    shutil.copyfile(root/'pubblicate.json', folder/'pubblicate.json')
    data = json.loads((root/'puntate.json').read_text(encoding='utf-8'))
    stories = data['puntate']
    images = {ep[k] for ep in stories for k in ('illustrazione','fumetto')}
    if data.get('copertina'):
        images.add(data['copertina'])
    for name in images:
        target = folder/'dist'/name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root/'dist'/name, target)
    check(folder, data)
    # Ventisei puntate con gruppi non contigui, due testi molto lunghi
    # e un paragrafo di più pagine, senza aggiungere asset all’archivio.
    sample = deepcopy(stories[0])
    sample.pop('stacchi_libro', None)
    sample.pop('unisci_libro', None)
    stories.clear()
    for i in range(26):
        ep = deepcopy(sample)
        ep.update(numero=i, id=f'prova-{i}', apertura=f'La storia\nnumero {i}',
                  titolo_racconto=f'Racconto di prova {i}')
        if i in (2,3):
            ep['racconto'] = sample['racconto']*(i*2)
        if i == 4:
            ep['racconto'] = [' '.join(f'Un’altra riga di testo {n}.' for n in range(220))]
        stories.append(ep)
    data['capitoli'] = [
        {'titolo':f'Gruppo {i}', 'puntate':[ep['id'] for ep in stories[i::3]]}
        for i in range(2)
    ]
    (folder/'pubblicate.json').write_text(json.dumps([[ep['numero'],ep['id']] for ep in stories]), encoding='utf8')
    proof = check(folder, data)
    assert len(proof.indici) > 1 and len(proof.fogli['prova-4']) > 1
