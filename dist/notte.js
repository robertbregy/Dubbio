(() => {
  // Il taccuino è già sul sito. Ogni foglio si apre alla sua ora, anche offline.
  let timer;
  function apri() {
    if (document.hidden) return;
    window.clearTimeout(timer);
    const ora = Date.now();
    let prossimo = Infinity, cambiato;
    // Una pagina appena riaperta può contenere segni aggiunti in un'altra notte.
    do {
      cambiato = false;
      for (const foglio of document.querySelectorAll('template[data-dal]')) {
        const dal = Date.parse(foglio.dataset.dal);
        if (ora >= dal) {
          foglio.replaceWith(foglio.content);
          cambiato = true;
        } else if (dal < prossimo) prossimo = dal;
      }
    } while (cambiato);
    if (Number.isFinite(prossimo)) {
      timer = window.setTimeout(apri, Math.min(prossimo - ora, 86400000));
    }
  }
  apri();
  window.addEventListener('pageshow', apri);
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) window.clearTimeout(timer);
    else apri();
  });

  const uscita = document.querySelector('footer a');
  // Dal ritratto del gatto si entra direttamente nel taccuino.
  // «Buona la prima» e gli accessi senza provenienza conservano l’uscita da Elio.
  if (document.referrer) {
    const da = new URL(document.referrer);
    const qui = new URL('.', location.href);
    if (da.origin === qui.origin && new URL('.', da).href === qui.href &&
        da.pathname !== location.pathname && /(?:\/|\/[a-z0-9-]+\.html)$/.test(da.pathname)) {
      const dalGatto = qui.pathname + 'secondo-dubbio.html' === location.pathname &&
        da.pathname !== qui.pathname + 'secondo-dubbio-buona-la-prima.html';
      da.hash = dalGatto ? 'dubbio' : 'elio';
      uscita.href = da.href;
    }
  }
  document.addEventListener('keydown', ev => {
    if (ev.key === 'Escape' && !ev.defaultPrevented && !ev.repeat) uscita.click();
  });
})();
