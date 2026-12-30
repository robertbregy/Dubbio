# Le avventure di Dubbio

Una rubrica di Robert Bregy. Il capitolo zero, «Il giorno dopo Natale», prende spunto dal post sulle fotografie dei figli. La scena è di fantasia. Il testo del racconto, la versione redazionale del post e i contributi dei lettori sono separati. Il collegamento a LinkedIn porta alla pubblicazione originale. I commenti sono sintetizzati senza nomi.

[Leggi sul sito](https://robertbregy.github.io/Dubbio/) · [Apri il libro in PDF](https://robertbregy.github.io/Dubbio/Dubbio.pdf)

## Leggere

Aprire `dist/index.html` da un browser anche senza connessione. I collegamenti esterni richiedono internet. La rubrica comprende il corto di Natale, la striscia, il biglietto di auguri e un’anticipazione sulla verifica dell’età. Il libro con indice è in `dist/Dubbio.pdf`. Nei lettori PDF che supportano la modalità affiancata, impostare la copertina a destra.

## Aggiungere un capitolo

1. Inserire le nuove immagini e l’eventuale video con trascrizione in `dist/media/`.
2. Aggiungere una voce alla fine di `puntate` in `puntate.json` sul modello del capitolo zero. Dare un identificativo unico in lettere minuscole, numeri e trattini. Aggiornare anche la data dell’edizione. Il campo `racconto` contiene la scena in prima persona, `testo` la versione del post e `lettori` le coppie domanda e sintesi. Per sostituire l’anticipazione sulla verifica dell’età, aggiornare il riquadro in fondo a `build.py`.
3. Usare Python 3.10 o successivo, installare Poppler con il comando `pdftoppm` disponibile e installare le dipendenze con `python3 -m pip install -r requirements.txt`.
4. Eseguire `python3 build.py`. Il programma genera una pagina per ciascuna puntata, porta l’ultima in apertura, aggiorna il PDF e rigenera le miniature. Controllare la resa di ogni pagina prima della pubblicazione. Per aggiornare solo le pagine web usare `python3 build.py --solo-web`.

## Pubblicare

Il ramo `main` contiene sorgenti e sito. Il ramo `gh-pages` contiene solo quanto è in `dist/` con `index.html` nella radice. I percorsi sono relativi per funzionare sotto `/Dubbio/`. La sorgente per GitHub Pages è la radice del ramo `gh-pages`. Dopo aver aggiornato `main` su GitHub, pubblicare dal clone locale con questi comandi.

```sh
git fetch origin &&
pub=$(git commit-tree origin/main:dist -p origin/gh-pages -m "Pubblica Dubbio") &&
git push origin "$pub:refs/heads/gh-pages"
```

Il nuovo commit conserva la cronologia del ramo di pubblicazione. Se Git rifiuta l’aggiornamento, verificare le modifiche al ramo prima di riprovare.

I caratteri Fraunces, DM Sans e Lora sono distribuiti con le rispettive licenze OFL in `dist/font/`. Non servono servizi esterni per mostrare caratteri, immagini o video.
