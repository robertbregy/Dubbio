"""Controlla con Poppler il PDF generato, incluse le strisce e i loro dialoghi."""
from pathlib import Path
import json
import re
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
folder = Path(sys.argv[1]) if len(sys.argv) > 1 else root
pdf = folder/'dist'/'Dubbio.pdf'
data = json.loads((folder/'puntate.json').read_text(encoding='utf-8'))


def estrai(*cmd):
    return subprocess.check_output(cmd, encoding='utf-8')


def normalizza(s):
    return ' '.join(s.split())


raw = pdf.read_bytes()
assert re.search(rb'/Lang\s*\(it-CH\)', raw)
assert re.search(r'Tagged:\s+yes', estrai('pdfinfo',pdf))
structure = estrai('pdfinfo','-struct-text',pdf)
pages = estrai('pdftotext','-enc','UTF-8',pdf,'-').rstrip().split('\f')
assert structure.count('  Sect\n') == len(pages) == raw.count(b'/StructParents ')
assert structure.count('H1 (block)') == 1 and data['titolo'] in structure
n = raw.count(b'/Subtype /Link')
assert n and n == raw.count(b'/StructParent ') == raw.count(b'/Type /OBJR')
assert n == len(re.findall(r'^\s*Object \d+ \d+', structure, re.M))
approvate = json.loads((folder/'pubblicate.json').read_text(encoding='utf8'))
urls = [(int(row[0]),row[2]) for row in
        (line.split() for line in estrai('pdfinfo','-url',pdf).splitlines()[1:]) if len(row) == 3]
last = 0
for ep in data['puntate']:
    title = normalizza(ep['apertura'])
    start = structure.index('H2 (block)\n      "' + title + '"', last)
    alt = ep['descrizione']
    marker = 'Figure ["'+alt+'"]'
    last = structure.index(marker, start)
    next_page = structure.index('  Sect\n',last)
    assert normalizza(alt) in normalizza(structure[last+len(marker):next_page])
    index = structure[:last].count('  Sect\n')-1
    assert normalizza(alt) in normalizza(pages[index]), ep['id']
    target = '/' + ep['id'] + '.html'
    if [ep['numero'],ep['id']] in approvate:
        assert [n for n,url in urls if url.endswith(target+'#trascrizione-striscia')] == [index+1]
    else:
        assert not any(url.partition('#')[0].endswith(target) for _,url in urls), ep['id']
print(f'OK · PDF strutturato in italiano, {len(pages)} pagine, {n} rimandi e {len(data["puntate"])} strisce leggibili in testo')
