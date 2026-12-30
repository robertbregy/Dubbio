# Le avventure di Dubbio

Una rubrica di Robert Bregy. Ogni capitolo abbina un racconto di fantasia in prima persona e una striscia in tre vignette. Sul sito i racconti sono separati dalle rielaborazioni dei post e dalle sintesi anonime della conversazione. I collegamenti a LinkedIn rimandano agli originali.

- [Capitolo zero · Il giorno dopo Natale](https://robertbregy.github.io/Dubbio/natale.html) — Le fotografie dei figli e gli auguri che passano di mano.
- [Capitolo uno · Il quiz del nonno](https://robertbregy.github.io/Dubbio/verifica-eta.html) — Verifica la tua età.

[Leggi sul sito](https://robertbregy.github.io/Dubbio/) · [Apri il libro in PDF](https://robertbregy.github.io/Dubbio/Dubbio.pdf)

## Leggere

Aprire `dist/index.html` da un browser anche senza connessione. I collegamenti esterni richiedono internet. Ogni puntata ha il suo corto, la trascrizione e l’illustrazione originale. Il libro con indice è in `dist/Dubbio.pdf`. Nei lettori PDF che supportano la modalità affiancata, impostare la copertina a destra.

## Aggiungere un capitolo

1. Inserire le nuove immagini e l’eventuale video con trascrizione in `dist/media/`.
2. Aggiungere una voce alla fine di `puntate` in `puntate.json` sul modello del capitolo zero. Dare un identificativo unico in lettere minuscole, numeri e trattini. Aggiornare anche la data dell’edizione. Il campo `racconto` contiene la scena in prima persona, `testo` la versione del post e `lettori` le coppie domanda e sintesi. Per il manifesto, indicare anche la didascalia e il testo del pulsante. L’elenco delle altre avventure si aggiorna automaticamente.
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
