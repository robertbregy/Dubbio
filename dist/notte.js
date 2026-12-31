(() => {
  // Il taccuino è già sul sito. Ogni foglio si apre alla sua ora, anche offline.
  function apri() {
    const ora = Date.now();
    for (const foglio of document.querySelectorAll('template[data-dal]')) {
      if (ora >= Date.parse(foglio.dataset.dal)) foglio.replaceWith(foglio.content);
    }
  }
  apri();
  window.addEventListener('pageshow', apri);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) apri(); });

  const uscita = document.querySelector('footer a');
  // Si torna al ritratto che ha fatto da ingresso. Link diretto o referrer
  // assente: il collegamento statico riporta allo stesso ritratto in home.
  if (document.referrer) {
    const da = new URL(document.referrer);
    const qui = new URL('.', location.href);
    if (da.origin === qui.origin && new URL('.', da).href === qui.href &&
        da.pathname !== location.pathname && /(?:\/|\/[a-z0-9-]+\.html)$/.test(da.pathname)) {
      da.hash = 'elio';
      uscita.href = da.href;
    }
  }
  document.addEventListener('keydown', ev => {
    if (ev.key === 'Escape' && !ev.defaultPrevented && !ev.repeat) uscita.click();
  });
})();
