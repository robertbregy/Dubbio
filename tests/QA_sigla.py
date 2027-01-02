"""Verifica i sette secondi finali dei corti. Richiede ffmpeg e ffprobe."""
from fractions import Fraction
from pathlib import Path
import json
import re
import subprocess
import sys

def verifica(film):
    def check(ok, msg):
        if not ok:
            raise ValueError(f"{film.name} · {msg}")

    streams = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_streams', '-of', 'json', film
    ]))['streams']
    check(streams and Fraction(streams[0]['avg_frame_rate']) == 24, "attesi 24 fps")
    start = int(streams[0]['nb_frames']) / 24 - 7
    check(start > 0, "manca la storia")
    ff = ['ffmpeg', '-nostdin', '-nostats', '-hide_banner', '-xerror', '-threads', '2']
    pix = subprocess.check_output(ff + [
        '-v', 'error', '-ss', str(start), '-i', film, '-an',
        '-vf', 'scale=96:120,format=gray', '-f', 'rawvideo', '-'
    ])
    size = 96*120
    check(len(pix) == 168*size, "attesi 7 secondi finali")
    check(max(pix[:24*size]) <= 4 and max(pix[24*size:25*size]) > 4, "verificare i 24 fotogrammi di nero prima della sigla")
    mute = subprocess.check_output(ff + [
        '-v', 'error', '-ss', str(start), '-i', film, '-t', '1', '-vn',
        '-ar', '48000', '-ac', '2', '-f', 's16le' if sys.byteorder == 'little' else 's16be', '-'
    ])
    samples = memoryview(mute).cast('h')
    check(len(samples) == 96000 and max(map(abs, samples)) <= 32, "suono durante il nero")
    scan = subprocess.run(ff + [
        '-ss', str(start+1), '-i', film, '-vn',
        '-af', 'atrim=end=6,ebur128=peak=true', '-f', 'null', '-'
    ], capture_output=True, text=True, check=True)
    # La sigla di riferimento si misura sulla traccia di distribuzione.
    summary = scan.stderr.rsplit('Summary:', 1)[-1]
    level = float(re.search(r'I:\s+([-0-9.]+) LUFS', summary)[1])
    peak = float(re.search(r'Peak:\s+([-0-9.]+) dBFS', summary)[1])
    check(abs(level + 12.5) <= .5, f"sigla {level} LUFS, attesi circa −12,5")
    check(peak < 0, f"picco reale {peak} dBTP")
    print(f"OK · {film.name} · nero e silenzio 1 s · sigla 6 s · {level} LUFS · {peak} dBTP")


if __name__ == '__main__':
    root = Path(__file__).resolve().parents[1]
    if len(sys.argv) > 1:
        films = map(Path, sys.argv[1:])
    else:
        eps = json.loads((root/'puntate.json').read_text(encoding='utf-8'))['puntate']
        films = (root/'dist'/ep['video'] for ep in eps if ep.get('video'))
    for film in films:
        verifica(film)
