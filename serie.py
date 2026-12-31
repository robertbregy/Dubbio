"""Numerazione della serie e indice tematico facoltativo."""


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
