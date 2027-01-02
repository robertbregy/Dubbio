"""Controllo indipendente del contenuto distribuibile. Non elimina i file estranei."""
import json
from hashlib import sha256
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
COMUNI = frozenset("""
.nojekyll Dubbio.pdf index.html vignette.html secondo-dubbio.html
secondo-dubbio-buona-la-prima.html stile.css corti.js lettura.js notte.css notte.js
gatto.svg occhiolino.svg sbadiglio.svg media/ritratti.webp media/raccolta.jpg
font/caveat/Caveat-Bold.woff font/caveat/Caveat-Regular.woff font/caveat/OFL.txt
font/dm-sans/DMSans_400Regular.ttf font/dm-sans/DMSans_700Bold.ttf font/dm-sans/OFL.txt
font/fraunces/Fraunces_400Regular.ttf font/fraunces/Fraunces_700Bold.ttf font/fraunces/OFL.txt
font/lora/Lora_400Regular.ttf font/lora/Lora_700Bold.ttf font/lora/OFL.txt
""".split())


def verifica_uscite(puntate, anteprima=False, root=ROOT):
    autorizzate = json.loads((root/'pubblicate.json').read_text(encoding='utf8'))
    elenco = [[p['numero'], p['id']] for p in puntate]
    if elenco[:len(autorizzate)] != autorizzate or (not anteprima and elenco != autorizzate):
        raise ValueError('Le puntate non corrispondono alle uscite approvate in pubblicate.json.')
    for p in puntate:
        link = p.get('link', '')
        if anteprima and not link and [p['numero'], p['id']] not in autorizzate:
            continue
        u = urlsplit(link)
        if (u.scheme != 'https' or u.netloc not in {'www.linkedin.com','linkedin.com'}
                or not any(u.path.startswith(prefix) and u.path[len(prefix):].strip('/') for prefix in ('/posts/', '/feed/update/'))):
            raise ValueError(f"Collegamento mancante o non valido per {p['id']}")


def attesi(puntate):
    nomi = set(COMUNI)
    for p in puntate:
        slug = p['id']
        nomi.update((slug+'.html', f'media/anteprima-{slug}.jpg'))
        prefisso = '' if slug == 'natale' else slug+'-'
        nomi.update(f'media/{prefisso}{lato}.jpg' for lato in ('sinistra','destra'))
        for chiave in ('illustrazione','fumetto','video','trascrizione','manifesto','locandina'):
            file = p.get(chiave)
            if file:
                if Path(file).parent != Path('media') or str(Path(file)) != file:
                    raise ValueError(f'Percorso multimediale non valido: {file}')
                nomi.add(file)
        nomi.update(p['illustrazione'].rsplit('.',1)[0]+f'-{w}.webp' for w in (320,720,1402))
        nomi.add(p['fumetto'].rsplit('.',1)[0]+'.webp')
        if p.get('video'):
            nomi.add(f'corto-{slug}.html')
        for key, _, frame in p.get('dubbi', []):
            nomi.update((f'dubbio-{key}.html', f'media/battuta-{frame}.jpg', f'media/dubbio-{key}.jpg'))
    return nomi


def verifica_dist(dist, puntate, anteprima=False, *, prima=False):
    """Prima della compilazione rifiuta gli estranei, dopo verifica anche le assenze."""
    previsti = attesi(puntate)
    presenti = set()
    if dist.is_symlink():
        raise ValueError('La cartella dist non può essere un collegamento')
    for file in dist.rglob('*'):
        nome = file.relative_to(dist).as_posix()
        if file.is_symlink():
            raise ValueError(f'Collegamento non ammesso in dist: {nome}')
        if file.is_file():
            presenti.add(nome)
    extra = presenti - previsti
    if extra:
        raise ValueError('File fuori elenco in dist: ' + ', '.join(sorted(extra)))
    if prima:
        return
    if previsti - presenti:
        raise ValueError('File mancanti in dist: ' + ', '.join(sorted(previsti - presenti)))
    for nome in presenti:
        file = dist / nome
        if nome != '.nojekyll' and not file.stat().st_size:
            raise ValueError(f'File vuoto: {nome}')
        if nome.endswith('.html') and not nome.startswith('secondo-dubbio'):
            privato = '<html lang="it" data-anteprima' in file.read_text(encoding='utf8')
            if privato != anteprima:
                raise ValueError(f'Pagina generata per un altro ambiente: {nome}')
    return presenti


def impronte(dist, nomi):
    return {nome: sha256((dist/nome).read_bytes()).hexdigest() for nome in sorted(nomi)}


def registra(dist, nomi):
    # Solo la compilazione pubblica può aggiornare il registro, esterno a dist.
    out = dist.parent/'distribuzione.json'
    tmp = out.with_suffix('.json.tmp')
    tmp.write_text(json.dumps(impronte(dist, nomi), indent=2) + '\n', encoding='utf8')
    tmp.replace(out)


def verifica_impronte(dist, nomi, *, solo_risorse=False):
    file = dist.parent/'distribuzione.json'
    if not file.is_file():
        raise ValueError('Registro di distribuzione assente. Eseguire la compilazione completa.')
    registro = json.loads(file.read_text(encoding='utf8'))
    if set(registro) != set(nomi):
        raise ValueError('Elenco dei file cambiato. Eseguire la compilazione completa.')
    if solo_risorse:
        nomi = {n for n in nomi if n.startswith(('media/', 'font/')) or n == 'Dubbio.pdf'}
    diversi = [n for n, h in impronte(dist, nomi).items() if registro[n] != h]
    if diversi:
        raise ValueError('Contenuto diverso dalla compilazione pubblica: ' + ', '.join(diversi))


def verifica_git(rif, nomi):
    """L’albero remoto da pubblicare deve essere proprio quello verificato localmente."""
    import subprocess
    def git(*args):
        return subprocess.check_output(['git', *args], cwd=ROOT)
    commit = git('rev-parse','--verify', '--end-of-options', rif+'^{commit}').strip().decode()
    elenco = git('ls-tree','-r','--name-only','-z',commit+':dist').decode().split('\0')
    if set(elenco[:-1]) != nomi:
        raise ValueError('La cartella dist del commit contiene file diversi da quelli verificati.')
    for file in ('pubblicate.json','puntate.json','rilascio.py','distribuzione.json'):
        if git('show',commit+':'+file) != (ROOT/file).read_bytes():
            raise ValueError('Versione locale diversa da quella da pubblicare: '+file)
    if subprocess.call(['git','diff','--quiet',commit,'--','dist/'], cwd=ROOT):
        raise ValueError('Il contenuto della cartella dist è cambiato.')
    return git('rev-parse',commit+':dist').strip().decode()


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--git', help='Verifica anche il commit e restituisce il suo albero dist')
    args = parser.parse_args()
    from serie import verifica_indirizzi
    episodi = json.loads((ROOT/'puntate.json').read_text(encoding='utf8'))['puntate']
    verifica_indirizzi(episodi)
    verifica_uscite(episodi)
    nomi = verifica_dist(ROOT/'dist', episodi)
    verifica_impronte(ROOT/'dist', nomi)
    if args.git:
        print(verifica_git(args.git, nomi))
    else:
        print(f'OK · {len(episodi)} puntate approvate, {len(nomi)} file pubblicabili.')
