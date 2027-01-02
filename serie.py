"""Numerazione della serie e indice tematico facoltativo."""
import re


def verifica_indirizzi(puntate):
    """Una sola pagina per indirizzo. Fallire prima di scrivere qualsiasi file."""
    pagine = {'index', 'secondo-dubbio', 'secondo-dubbio-buona-la-prima', 'vignette'}
    numeri = set()
    def riserva(nome):
        if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', nome) or nome in pagine:
            raise ValueError(f'Indirizzo non valido o già assegnato: {nome}.html')
        pagine.add(nome)
    for p in puntate:
        riserva(p['id'])
        numero = str(p['numero'])
        if numero in numeri:
            raise ValueError(f'Numero di puntata duplicato: {numero}')
        numeri.add(numero)
        if p.get('video'):
            riserva('corto-' + p['id'])
        for slug, battuta, frame in p.get('dubbi', []):
            riserva('dubbio-' + slug)
            if not battuta.strip() or not str(frame).isdecimal():
                raise ValueError(f'Vignetta incompleta: {slug}')


def puntata(ep):
    numero = str(ep['numero'])
    return 'Puntata ' + {'0': 'zero', '1': 'uno'}.get(numero, numero)


def indice(data):
    """Raggruppa l’archivio senza cambiare l’ordine di pubblicazione della serie."""
    puntate = data['puntate']
    disponibili = {ep['id'] for ep in puntate}
    gruppi = []
    for n, capitolo in enumerate(data.get('capitoli', []), 1):
        titolo = capitolo['titolo'].strip()
        ids = capitolo['puntate']
        if not titolo or not ids:
            raise ValueError(f'Capitolo {n} senza titolo o puntate')
        if len(set(ids)) != len(ids) or not disponibili.issuperset(ids):
            raise ValueError(f'Puntata assente o ripetuta nel capitolo {n}')
        gruppi.append((f'Capitolo {n} · {titolo}', [ep for ep in puntate if ep['id'] in ids]))
        disponibili.difference_update(ids)
    if disponibili:
        gruppi.append(('Altre puntate' if gruppi else '', [ep for ep in puntate if ep['id'] in disponibili]))
    return gruppi
