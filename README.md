# Le avventure di Dubbio

Una rubrica di Robert Bregy. Elio racconta in prima persona quello che succede a casa con suo figlio e con Dubbio, il gatto nero che si siede sul tasto Invio. Il figlio ha scelto di presentarsi di spalle. Trovate tutti e tre in [I personaggi](https://robertbregy.github.io/Dubbio/#chi). Le storie, le strisce, i corti e le scene «Dopo la storia» sono di fantasia. I commenti dei lettori sono riassunti senza nomi e i post originali si leggono su LinkedIn.

## [Capitolo 1 · Genitori, figli e altri dispositivi](https://robertbregy.github.io/Dubbio/#puntate)

- [Puntata zero · Solo alla nonna?](https://robertbregy.github.io/Dubbio/natale.html) — Le fotografie dei figli e gli auguri che passano di mano.
- [Puntata uno · Verifica la tua età.](https://robertbregy.github.io/Dubbio/verifica-eta.html) — Un quiz sul computer del nonno e una domanda a tavola.

[Leggi sul sito](https://robertbregy.github.io/Dubbio/) · [Apri il libro in PDF](https://robertbregy.github.io/Dubbio/Dubbio.pdf)

## Leggere

Aprire `dist/index.html` da un browser anche senza connessione. I collegamenti esterni richiedono internet. Ogni puntata ha il suo corto, la trascrizione e l’illustrazione originale. Dopo la striscia si può passare alla puntata successiva. I numeri degli scambi con i lettori rimangono stabili anche se si cambia lo scambio in evidenza. Il libro con indice è in `dist/Dubbio.pdf`. Da ogni puntata del libro si può tornare al racconto, al corto o alla discussione sul sito. Nei lettori PDF che supportano la modalità affiancata, impostare la copertina a destra.

## Animazione dei corti

Le puntate zero e uno adottano il cut-out digitale. I personaggi si muovono a 12 pose al secondo, con 24 fotogrammi al secondo nel film. La scena a tavola della puntata uno è il riferimento per le proporzioni di Elio e del figlio. I dialoghi sono scritti. Per ogni rimontaggio aggiornare la trascrizione, la durata e il fotogramma di copertina del lettore verticale nel campo facoltativo `locandina`. Le illustrazioni dei racconti e le vignette restano autonome.

## Standard audio dei corti

Standard sonoro · In punta di zampe

Aprire direttamente sul racconto con la base «In punta di zampe». Usare la stessa registrazione fino all’ultima immagine, anche sotto la battuta finale. Adattarne la durata conservando l’intonazione. Per storie più lunghe, riprendere una frase intera con una breve dissolvenza incrociata prima della coda. Mantenere il ritmo nei cambi di scena. Abbassare il volume localmente per lasciare spazio agli effetti. I dialoghi restano scritti.

Dopo l’ultimo fotogramma della storia, inserire 24 fotogrammi di nero e silenzio a 24 fps. Poi mostrare per 6 secondi il cartello della serie con «Puntata» e numero, titolo e autore. Far coincidere il primo attacco di «Pizzicato 07» con la comparsa del cartello e lasciare risuonare l’ultima nota. La sigla compare solo qui.

## Puntate e capitoli

La pagina iniziale presenta l’ultima uscita e rimanda agli indirizzi permanenti per racconti, strisce e scambi. Restano visibili le tre uscite più recenti. Le precedenti si consultano anche senza JavaScript. Dalla sesta uscita si attiva la ricerca per titolo, numero, capitolo e tema.

Nella home e nelle puntate il «dis» è una correzione a penna temporanea. Compare al passaggio del mouse e con il focus da tastiera. Sugli schermi tattili ricompare quando il marchio torna in vista. Nel libro e nelle anteprime il titolo rimane «Le avventure di Dubbio». Le tre immagini dei personaggi condividono il file `media/ritratti.webp`, in tre riquadri quadrati affiancati nell’ordine Elio, Dubbio e figlio. Le immagini delle singole battute in `grafica` sono senza firma. Dopo averle aggiornate, eseguire `sh grafica/firma.sh` e controllare i ritagli delle anteprime.

Per preparare una copia locale con il campo LinkedIn vuoto usare `python3 build.py --anteprima` nella copia di lavoro separata. La compilazione ordinaria richiede il collegamento a ogni post e controlla che numeri e identificativi delle puntate coincidano con le uscite approvate in `pubblicate.json`. Aggiungere una voce a questo elenco solo quando la pubblicazione della puntata è autorizzata. Tenere separata la copia di lavoro privata. L’opzione `--anteprima` disattiva la condivisione e contrassegna le pagine della serie per escluderle dal rilascio. Per controllarle usare `python3 -B tests/QA_sito.py --anteprima`.

`rilascio.py` calcola i file consentiti a partire dalle puntate e dalle risorse comuni. La compilazione e i test si fermano anche nel caso di file senza link. Conservare le risorse dismesse in `archivio/`, fuori da `dist/`. La compilazione pubblica registra le impronte SHA-256 dei file in `distribuzione.json`. Prima del rilascio controllare le modifiche al registro e includerlo nel commit. La modalità `--solo-web` rifiuta di riutilizzare un libro, un carattere o un file multimediale che non corrisponda all’ultima compilazione pubblica. La modalità `--anteprima` lascia inalterato il registro.


Ogni uscita è una puntata e mantiene il proprio numero nella serie. Il titolo della puntata in `apertura` resta lo stesso sulla copertina, nel sito, nel libro, nell’indice e nei segnalibri del PDF. Il titolo letterario di Elio, `titolo_racconto`, lo accompagna come sottotitolo. Il campo `invito` apre la scena in copertina e nelle condivisioni senza anticipare la battuta. Nel libro la narrazione è composta in Lora a 14,25 punti, i dialoghi hanno un rientro e l’ultima battuta breve è seguita da un’impronta. I racconti lunghi proseguono su più pagine. Il finale rimane a sinistra della striscia.

Per scandire le scene nel PDF, indicare in `stacchi_libro` i numeri dei capoversi che aprono una scena, contando da 1. Con `unisci_libro` si può accostare una frase di narrazione alla precedente sulla stessa riga. Entrambi i campi sono facoltativi e si riferiscono alla numerazione originale di `racconto`. Dopo una modifica al testo controllare gli stacchi. La versione web conserva tutti gli a capo e gli indirizzi di lettura.

Un capitolo raccoglie le puntate che trattano uno stesso tema. In `puntate.json`, lasciare `capitoli` vuoto finché si desidera un archivio cronologico. Per attivare un capitolo, inserire un oggetto con `titolo` e `puntate`, indicando in quest’ultimo campo la lista degli identificativi. L’archivio del sito raggruppa le puntate in ordine di pubblicazione all’interno di ciascun capitolo. Le puntate senza capitolo restano visibili. La numerazione, i collegamenti tra una puntata e la successiva e l’ordine del libro seguono sempre la cronologia generale.

## Aggiungere una puntata

1. Inserire le nuove immagini e l’eventuale video con trascrizione in `dist/media/`.
2. Aggiungere una voce alla fine di `puntate` in `puntate.json` sul modello della puntata zero. Dare un identificativo unico in lettere minuscole, numeri e trattini. Aggiornare anche la data dell’edizione. Il campo `racconto` contiene la scena in prima persona, `testo` la scena «Dopo la storia», `domanda_post` la battuta da condividere e `lettori` gli scambi coi lettori. Il campo facoltativo `in_evidenza` indica il numero (a partire da 1) dello scambio da aprire in cima. Lasciare gli scambi nel loro ordine originale per preservare i collegamenti condivisi. La versione negli indirizzi di video, trascrizioni, fogli di stile e script dipende dal contenuto del file. Verificare che il papà si chiami Elio anche nei fumetti, nei corti, nei testi alternativi e nelle trascrizioni. Robert firma la rubrica. L’indice si aggiorna automaticamente.
3. Usare Python 3.10 o successivo, installare Poppler con il comando `pdftoppm` disponibile e installare le dipendenze con `python3 -m pip install -r requirements.txt`.
4. Per le prove in una copia separata eseguire `python3 build.py --anteprima`. Quando la puntata è autorizzata, completare il link LinkedIn e aggiornare `pubblicate.json` nel progetto pubblico. Eseguire `python3 build.py`. Il programma genera una pagina per ciascuna puntata, porta l’ultima in apertura, aggiorna il PDF e rigenera le miniature. Il modulo `anteprime.py` impagina le immagini da 1200 × 630 pixel per i collegamenti condivisi. Controllare che il titolo entri nelle due righe di `apertura`. In caso di cambio di dominio aggiornare `SITE` in `libro.py` e `site` in `build.py`. Controllare la resa di ogni pagina prima della pubblicazione. Per aggiornare solo le pagine web usare `python3 build.py --solo-web`.

### Note di Dubbio e vignette

Il campo facoltativo `nota_corto` in `puntate.json` contiene le parole di Dubbio senza caporali. La nota compare dopo l’ultima frase di Elio, accanto al collegamento al corto. Per un commento da far leggere solo dopo la visione, usare `dopo_corto`. Il collegamento al video rimane disponibile anche quando il gatto tace. Il pulsante «Condividi il racconto» punta sempre all’inizio del testo nella pagina permanente della puntata.

Per aggiungere una vignetta, salvare il JPEG originale di 720 × 900 pixel senza firma in `grafica/battuta-N.jpg` e usare lo stesso numero nella voce `dubbi`. Prima della compilazione eseguire `sh grafica/firma.sh` con ImageMagick 7. Il comando applica la firma di Robert Bregy in basso a destra alle copie distribuite in `dist/media/`. Ogni esecuzione riparte dagli originali. Le anteprime social usano gli originali perché riportano già il nome dell’autore.

Ogni vignetta mantiene un identificativo unico in tutta la raccolta. Il sito verifica gli indirizzi prima di generare le pagine. In `scene` descrivere la scena per chi usa un lettore di schermo. Per il ritaglio delle anteprime, `tagli_anteprime` accetta il margine superiore in pixel e la posizione orizzontale da 0 a 1. Verificare che la coda della nuvoletta rimanga fuori dall’inquadratura. La pagina iniziale mostra al massimo tre vignette, ogni puntata mostra le sue e [I dubbi di Dubbio](https://robertbregy.github.io/Dubbio/vignette.html) le raccoglie per capitolo.

## Verifiche prima della pubblicazione

Il libro include una struttura logica in italiano, le trascrizioni delle strisce e i rimandi etichettati. Per i controlli del PDF usare gli strumenti Poppler (`pdftoppm`, `pdftotext`, `pdfinfo`). Per verificare i corti servono FFmpeg e ffprobe. La sigla di riferimento misura circa −12,5 LUFS nei sei secondi finali del file di distribuzione.

```sh
python3 build.py &&
python3 -B tests/QA_sito.py &&
python3 -B tests/QA_rilascio.py &&
python3 -B tests/QA_libro.py &&
python3 -B tests/QA_accessibilita.py &&
node tests/QA_galleria.cjs &&
node tests/QA_lettura.cjs &&
node tests/QA_rarita.cjs &&
node tests/QA_notte.cjs
```

Verificare inoltre ogni nuovo montaggio con `python3 -B tests/QA_sigla.py percorso/del/corto.mp4`. Senza argomenti il comando misura tutti i corti. La verifica segnala anche se la sigla di una versione precedente ha un volume diverso dal riferimento.

## Pubblicare

Il ramo `main` contiene sorgenti e sito. Il ramo `gh-pages` contiene solo quanto è in `dist/` con `index.html` nella radice. I percorsi sono relativi per funzionare sotto `/Dubbio/`. La sorgente per GitHub Pages è la radice del ramo `gh-pages`. Dopo aver aggiornato `main` su GitHub, pubblicare dal clone locale con questi comandi.

```sh
git fetch origin &&
albero=$(python3 -B rilascio.py --git origin/main) &&
pub=$(git commit-tree "$albero" -p origin/gh-pages -m "Pubblica Dubbio") &&
git push origin "$pub:refs/heads/gh-pages"
```

Il controllo confronta l’elenco autorizzato e i file locali con il commit che si sta per pubblicare. Il nuovo commit conserva la cronologia del ramo di pubblicazione. Se Git rifiuta l’aggiornamento, verificare le modifiche al ramo prima di riprovare.

I caratteri Fraunces, DM Sans e Lora sono distribuiti con le rispettive licenze OFL in `dist/font/`. Non servono servizi esterni per mostrare caratteri, immagini o video.

## Note di redazione

Quando una conversazione prosegue, usare `repliche` nella puntata corrispondente. La chiave è il numero originale dello scambio in `lettori`, partendo da 1. Aggiungere in ordine una lista per ogni replica, con il nuovo intervento anonimizzato seguito dai paragrafi della risposta. Lo scambio mantiene lo stesso indirizzo e conta una sola volta nell’indice.

A ogni aggiornamento del sito, aggiornare anche «Secondo Dubbio». Aggiungere un appunto o rielaborare quelli in programma in `taccuino.json`, poi rigenerare e verificare la pagina segreta. Dubbio sceglie i propri argomenti e pubblica a intervalli irregolari, indipendentemente dalle puntate di Elio. Le sue annotazioni a margine restano rarissime, imprevedibili e graffianti.

Nella sezione Personaggi, il ritratto e il nome di Dubbio aprono direttamente il taccuino con un unico collegamento. Anche il gatto accanto alla battuta in fondo alla pagina apre il taccuino. «Secondo Dubbio» sotto Elio apre «Buona la prima», da cui si può proseguire con «Sfoglia il taccuino». Rimane fuori dai menu, dal PDF e dalle anteprime social. La richiesta di esclusione dai motori di ricerca non rende privati i file.

Aggiungere gli appunti in ordine cronologico in `taccuino.json`. Usare un orario ISO con l’offset svizzero della data scelta. I fogli iniziali sono leggibili anche senza script. Per le date successive al debutto il browser mostra le voci già scritte al caricamento, durante la lettura e al ritorno sulla pagina, in base all’orologio del dispositivo. Le voci future sono visibili nel sorgente. Non inserire bozze riservate. Le notti più recenti sono in alto e le note della stessa data si leggono in ordine di scrittura.

A ogni ritorno idoneo si fa una sola estrazione. L’occhiolino e lo sbadiglio hanno il 4% ciascuno, la matita il 2%, l’impronta l’1%. Nell’89% dei casi Dubbio si fa gli affari suoi. Le percentuali indicano la possibilità di un gesto, che può passare inosservato o richiedere tempo di lettura. Al primo accesso è possibile soltanto lo sbadiglio.

Per un nuovo sorteggio occorrono almeno 30 minuti di assenza e deve essere finito il riposo di 3–7 giorni che segue un gesto. L’impronta, quando c’è, accompagna «Secondo Dubbio» per 30 minuti nella stessa scheda, anche cambiando puntata. Il collegamento funziona sempre, anche senza JavaScript.

`margini.json` associa una postilla a una frase di Elio e al tratto esatto da segnare. Scegliere `linea`, `cerchio` o `taglio`. Se la frase cambia o ricorre due volte, la compilazione lo segnala. Il lettore deve fermarsi sulla frase scelta. Dopo un segno passano da 21 a 45 giorni prima che la matita possa riapparire sullo stesso browser. Nessun tracciamento esterno. I test locali si eseguono con `node tests/QA_rarita.cjs` e `node tests/QA_notte.cjs`.

Per il tratto a mano si usano due pesi di Caveat, distribuiti con la licenza OFL in `dist/font/caveat/`.

Nel taccuino, `a_matita` raccoglie le aggiunte successive di un’altra mano in fondo a un singolo appunto. Ogni aggiunta ha un proprio `quando` con fuso svizzero e una lista di `righe`. La data può essere molto posteriore a quella del foglio. Le note di questa seconda mano restano lì. Solo le incursioni di Dubbio nei racconti di Elio dipendono dal caso.
