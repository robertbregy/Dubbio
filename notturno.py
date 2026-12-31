"""Il taccuino di Dubbio segue la sua cronologia, indipendente dalle puntate."""
from datetime import datetime
from html import escape as e
import json
from pathlib import Path
from zoneinfo import ZoneInfo

root = Path(__file__).resolve().parent
mesi = ('gennaio', 'febbraio', 'marzo', 'aprile', 'maggio', 'giugno',
        'luglio', 'agosto', 'settembre', 'ottobre', 'novembre', 'dicembre')
zona = ZoneInfo('Europe/Zurich')


def margini(puntate):
    """Le correzioni sono agganciate alle parole di Elio, mai a un numero di riga."""
    notes = json.loads((root/'margini.json').read_text(encoding='utf8'))
    racconti = {p['id']: p.get('racconto', []) for p in puntate}
    elenco = {}
    for slug, righe in notes.items():
        for item in righe:
            frase, tratto = item['frase'], item['tratto']
            key = (slug, frase)
            if (key in elenco or racconti[slug].count(frase) != 1 or
                not tratto or frase.count(tratto) != 1 or not item['nota'].strip() or
                item['segno'] not in ('linea', 'cerchio', 'taglio')):
                raise ValueError(f'Controllare la postilla in {slug} per «{frase}»')
            prima, _, dopo = frase.partition(tratto)
            elenco[key] = (
                f'{e(prima)}<span data-graffio="{e(item["nota"])}" '
                f'data-segno="{item["segno"]}">{e(tratto)}</span>{e(dopo)}'
                '<span class="postilla" role="note" aria-label="Dubbio"></span>'
            )
    return elenco


def pagina(appunto, quando):
    date = quando.astimezone(zona)
    giorno = f'{date.day} {mesi[date.month - 1]} {date.year}'
    ora = date.strftime('%H.%M')
    titolo = f'<h2>{e(appunto["titolo"])}</h2>' if 'titolo' in appunto else ''
    righe = ''.join(f'<p>{e(t)}</p>' for t in appunto.get('righe', []))
    if 'ricerche' in appunto:
        lista = ''.join(f'<li><span>{e(t)}</span>{e(q)}</li>' for t,q in appunto['ricerche'])
        righe += f'<ol aria-label="Ricerche">{lista}</ol>'
    if 'matita' in appunto:
        righe += f'<p class="matita">{e(appunto["matita"])}</p>'
    if not righe:
        raise ValueError(f'Appunto vuoto del {giorno}')
    # Un'altra mano può tornare, anche mesi dopo, su una pagina già scritta.
    ultima = quando
    for aggiunta in appunto.get('a_matita', []):
        data = datetime.fromisoformat(aggiunta['quando'])
        if data.tzinfo is None or data <= ultima or not aggiunta['righe']:
            raise ValueError(f'Postilla fuori sequenza o vuota per {giorno}')
        ultima = data
        testo = '<br>'.join(e(t) for t in aggiunta['righe'])
        righe += (f'<template data-dal="{data.astimezone(zona).isoformat()}">'
                  f'<p class="quaderno" role="note" aria-label="Una grafia diversa">{testo}</p></template>')
    return f'''<article>
<time datetime="{date.isoformat()}">{giorno}<span>{ora}</span></time>
<div>{titolo}{righe}</div>
</article>'''


def genera(dist, resource):
    note = json.loads((root/'taccuino.json').read_text(encoding='utf8'))
    giorni = {}
    precedente = None
    for appunto in note:
        quando = datetime.fromisoformat(appunto['quando'])
        if quando.tzinfo is None or (precedente and quando <= precedente):
            raise ValueError('Data del taccuino senza fuso orario o fuori sequenza')
        precedente = quando
        voce = pagina(appunto, quando)
        # I fogli successivi al debutto vengono aperti dal browser alla data indicata.
        giorno = quando.astimezone(zona).date().isoformat()
        if giorno > '2026-12-31':
            voce = f'<template data-dal="{quando.isoformat()}">{voce}</template>'
        giorni.setdefault(giorno, []).append(voce)
    # Prima la notte più recente, ma all'interno di una notte la battuta precede la rettifica.
    testi = [voce for giorno in reversed(giorni) for voce in giorni[giorno]]
    modello = (root/'notturno.html').read_text(encoding='utf8')
    pagina_html = (modello.replace('@@STILE@@', resource('notte.css'))
                          .replace('@@SCRIPT@@', resource('notte.js'))
                          .replace('@@APPUNTI@@', '\n'.join(testi)))
    (dist/'secondo-dubbio.html').write_text(pagina_html, encoding='utf8')
