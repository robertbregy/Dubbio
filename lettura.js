const find = s => document.querySelector(s);
const menu = find('#toggle');
const sections = find('#voci');
const mobile = window.matchMedia('(max-width:790px)');
const setMenu = open => {
  menu.setAttribute('aria-expanded', String(open));
  find('.head').classList.toggle('active', open);
};
const menuOpen = () => menu.getAttribute('aria-expanded') === 'true';
const menuLinks = () => Array.from(sections.querySelectorAll('a')).filter(a => a.getClientRects().length);
menu.onclick = () => setMenu(!menuOpen());
mobile.addEventListener('change', () => setMenu(false));
document.addEventListener('focusin', ev => {
  if (menuOpen() && !menu.contains(ev.target) && !sections.contains(ev.target)) setMenu(false);
});
sections.addEventListener('click', ev => {
  const link = ev.target.closest('a');
  if (!link || !menuOpen()) return;
  setMenu(false);
  const target = link.hash && document.getElementById(link.hash.slice(1));
  if (target) {
    target.tabIndex = -1;
    target.focus({preventScroll:true});
  } else menu.focus();
});
document.addEventListener('click', ev => {
  if (menuOpen() && !menu.contains(ev.target)) setMenu(false);
});
document.addEventListener('keydown', ev => {
  if (!mobile.matches) return;
  if (ev.key === 'Escape' && menuOpen()) {
    setMenu(false);
    menu.focus();
    return;
  }
  if (ev.target === menu && ['ArrowDown','ArrowUp'].includes(ev.key)) {
    ev.preventDefault();
    setMenu(true);
    menuLinks().at(ev.key === 'ArrowDown' ? 0 : -1)?.focus();
  } else if (menuOpen() && sections.contains(ev.target)) {
    const links = menuLinks(), index = links.indexOf(ev.target);
    const move = {ArrowDown:(index+1)%links.length, ArrowUp:index-1, Home:0, End:-1};
    if (Object.hasOwn(move,ev.key)) {
      ev.preventDefault();
      links.at(move[ev.key]).focus();
    }
  }
});
// Anche i vecchi indirizzi della home raggiungono la pagina di lettura.
function reveal(hash) {
  if (!hash) return;
  if (document.body.classList.contains('front') &&
      /^#(?:testo|striscia|trascrizione-striscia|originale|lettori|discussione|scambio-\d+|riga-\d+)$/.test(hash)) {
    location.replace(document.body.dataset.story + '.html' + hash);
    return;
  }
  const target = document.getElementById(hash.slice(1));
  for (let node = target; node; node = node.parentElement) {
    if (node.tagName === 'DETAILS') node.open = true;
  }
}
reveal(location.hash);
window.addEventListener('hashchange', () => reveal(location.hash));
// Anche una seconda pressione sullo stesso link riapre le sezioni.
document.addEventListener('click', event => {
  const a = event.target.closest('a[href^="#"]');
  if (a && !event.metaKey && !event.ctrlKey && !event.shiftKey && !event.altKey) reveal(a.hash);
}, true);
const viewer = find('#viewer');
const notice = find('#notice');
let timeout;
function notify(message, duration = 3200) {
  notice.textContent = message;
  clearTimeout(timeout);
  timeout = setTimeout(()=>notice.textContent='',duration);
}
for (const btn of document.querySelectorAll('.share')) {
  if (document.documentElement.hasAttribute('data-anteprima')) continue;
  const thread = btn.closest('.list details');
  const target = thread || btn.closest('#originale');
  const network = ['http:', 'https:'].includes(location.protocol);
  if (!network && thread) continue;
  btn.hidden = false;
  btn.onclick = async () => {
    const quote = thread?.querySelector('summary') || btn.previousElementSibling;
    const text = quote.textContent + ' — Dubbio, di Robert Bregy';
    const data = {title:document.title, text};
    if (network && target) {
      // Una volta uscita la prossima puntata, la pagina iniziale cambierà.
      data.url = new URL(document.body.dataset.story+'.html#'+target.id, location.href).href;
    }
    if (navigator.share) {
      try { await navigator.share(data); return; }
      catch (err) { if (err.name === 'AbortError') return }
    }
    const payload = [text, data.url].filter(Boolean).join('\n');
    const message = thread ? 'Collegamento copiato' : 'Domanda copiata';
    try {
      await navigator.clipboard.writeText(payload);
      notify(message);
    } catch {
      const area = document.createElement('textarea');
      area.value = payload;
      area.setAttribute('aria-label', 'Testo da copiare');
      area.style.position = 'fixed';
      area.style.top = '0';
      document.body.appendChild(area);
      area.select();
      let copied = false;
      try { copied = document.execCommand('copy'); } catch {}
      area.remove();
      btn.focus({preventScroll:true});
      if (copied) notify(message);
      else window.prompt('Copia il testo', payload);
    }
  };
}

// Un solo segnalibro per la raccolta, conservato nel browser.
const key = 'Dubbio:elio:segnalibro';
const resume = find('#resume');
const firstVisit = find('#first-visit');
const question = firstVisit?.querySelector?.('span');
// La visita è indipendente dal segnalibro. «Comincia dall'inizio» resta disponibile.
try {
  if (question && localStorage.getItem('dubbio:ultima-visita')) question.remove();
} catch {}
const lines = Array.from(document.querySelectorAll('.prose p'));
function showBookmark() {
  resume.hidden = true;
  if (firstVisit) firstVisit.hidden = false;
  try {
    const saved = JSON.parse(localStorage.getItem(key));
    const link = Array.from(document.querySelectorAll('.episode [data-id]'))
      .find(a => a.dataset.id === saved?.id);
    if (!link || !Number.isInteger(saved.line) || saved.line < 1) return;
    if (saved.line >= Number(link.dataset.length)) return;
    resume.href = link.href.split('#')[0]+'#riga-'+saved.line;
    resume.textContent = 'Riprendi la lettura · '+link.firstChild.textContent.trim();
    question?.remove();
    resume.hidden = false;
    if (firstVisit) firstVisit.hidden = true;
    return saved;
  } catch {}
}
let pending, scrollUntil = 0, reading = false, resumed = 0;
function interruptReading() {
  clearTimeout(pending);
  scrollUntil = 0;
  reading = false;
  resumed = 0;
}
function openBookmark(event) {
  interruptReading();
  if (event?.persisted) question?.remove();
  const saved = showBookmark();
  if (!saved || saved.id !== document.body.dataset.story ||
      window.location?.hash !== '#riga-'+saved.line) return;
  // Riprendendo nelle ultime righe, il finale può già stare tutto sullo schermo.
  resumed = saved.line;
  pending = setTimeout(remember, 1400);
}
function remember() {
  if (!lines.length || document.hidden || viewer.open) return;
  const first = lines[0].getBoundingClientRect();
  const last = lines.at(-1).getBoundingClientRect();
  const y = 52;
  const id = document.body.dataset.story;
  try {
    // Una sosta nel racconto (o la ripresa dal segnalibro) e il finale visibile.
    const row = resumed && lines[resumed-1].getBoundingClientRect();
    const atResume = row && row.top < innerHeight && (row.bottom > 0 || scrollUntil);
    if (last.bottom <= innerHeight) {
      const finished = (reading || atResume) && last.top >= 0 && first.top < 0;
      interruptReading();
      if (finished && JSON.parse(localStorage.getItem(key))?.id === id) {
        localStorage.removeItem(key);
        showBookmark();
      }
      return;
    }
    // Lo spostamento automatico all'ancora non deve sovrascrivere la riga salvata.
    if (resumed && !scrollUntil) return;
    resumed = 0;
    reading = first.top <= innerHeight / 2;
    if (first.top > y) return;
    const line = lines.findLastIndex(p => p.getBoundingClientRect().top <= y)+1;
    if (!line || line === lines.length) return;
    localStorage.setItem(key, JSON.stringify({id,line}));
    showBookmark();
  } catch {}
}
// Solo lo scorrimento volontario può spostare il segnalibro, inclusa l'inerzia del touch.
function manualScroll() { scrollUntil = Date.now() + 500; }
window.addEventListener('wheel', manualScroll, {passive:true});
window.addEventListener('touchmove', manualScroll, {passive:true});
window.addEventListener('pointerdown', ev => {
  if (ev.clientX >= document.documentElement.clientWidth) manualScroll();
}, {passive:true});
window.addEventListener('keydown', ev => {
  if (['Home','End'].includes(ev.key) || ev.metaKey || ev.ctrlKey) interruptReading();
  else if (['ArrowDown','ArrowUp','PageDown','PageUp',' '].includes(ev.key)) manualScroll();
});
window.addEventListener('scroll',()=>{
  clearTimeout(pending);
  if (document.hidden || viewer.open) return;
  if (Date.now() > scrollUntil) {
    if (resumed && !scrollUntil) pending = setTimeout(remember, 1400);
    return;
  }
  manualScroll();
  pending = setTimeout(remember, 1400);
},{passive:true});
document.addEventListener('click', ev => {
  if (ev.target.closest('a[href]')) interruptReading();
}, true);
for (const event of ['pagehide','popstate']) window.addEventListener(event, interruptReading);
for (const event of ['pageshow','hashchange']) window.addEventListener(event, openBookmark);
document.addEventListener('visibilitychange', () => {
  if (document.hidden) {
    clearTimeout(pending);
    scrollUntil = 0;
  } else if (resumed) openBookmark();
});
window.addEventListener('storage', ev => {
  if (ev.key === 'dubbio:ultima-visita' && ev.newValue) question?.remove();
  if (ev.key === key || ev.key === null) { interruptReading(); showBookmark(); }
});

// Sul touch la penna riparte quando il logo torna in vista.
for (const logo of document.querySelectorAll('.logo')) {
  let timer, auto, hover = false, focus = false;
  const show = () => {
    clearTimeout(timer);
    clearTimeout(auto);
    if (logo.classList.contains('marked')) {
      for (const path of logo.querySelectorAll('.ink path')) {
        for (const animation of path.getAnimations()) animation.currentTime = 0;
      }
    }
    logo.classList.add('marked');
  };
  const leave = () => {
    if (hover || focus) return;
    clearTimeout(timer);
    timer = setTimeout(() => logo.classList.remove('marked'), 2000);
  };
  logo.addEventListener('pointerenter', event => {
    if (event.pointerType === 'touch') return;
    hover = true;
    show();
  });
  logo.addEventListener('pointerleave', event => {
    if (event.pointerType === 'touch') return;
    hover = false;
    leave();
  });
  logo.addEventListener('focus', () => {
    focus = logo.matches(':focus-visible');
    if (focus && !hover) show();
  });
  logo.addEventListener('blur', () => { focus = false; leave(); });
  if (!matchMedia('(any-pointer: coarse)').matches) continue;
  let armed = true;
  const schedule = () => {
    clearTimeout(auto);
    auto = setTimeout(() => {
      if (hover || focus || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
      show();
      timer = setTimeout(leave, 800);
    }, 850);
  };
  const observer = new IntersectionObserver(entries => {
    for (const entry of entries) {
      if (entry.intersectionRatio === 0) {
        armed = true;
        clearTimeout(auto);
        if (!hover && !focus) logo.classList.remove('marked');
      } else if (armed && entry.intersectionRatio >= .85) {
        armed = false;
        schedule();
      }
    }
  }, {threshold: [0, .01, .85]});
  observer.observe(logo);
  window.addEventListener('pageshow', event => {
    if (!event.persisted) return;
    armed = true;
    observer.disconnect();
    observer.observe(logo);
  });
}


// Senza script le puntate precedenti restano accessibili con il riepilogo nativo.
(() => {
  const box = document.querySelector('#puntate .issue-search');
  if (!box) return;
  const archive = box.closest('#puntate');
  const input = box.querySelector('input');
  const clear = box.querySelector('button');
  const status = box.querySelector('[role="status"]');
  const past = archive.querySelector('.past-issues');
  const summary = past.querySelector('summary');
  const caption = summary.textContent;
  const normalize = value => value.toLowerCase().normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '').replace(/[^a-z0-9]+/g, ' ').trim();
  const groups = Array.from(archive.querySelectorAll('.issue-group'), group => {
    const chapter = group.querySelector('.group-title')?.textContent || '';
    const rows = Array.from(group.querySelectorAll('.episode'), row => {
      const title = row.querySelector('.episode-title').textContent;
      return {row, text:normalize([chapter, title, row.dataset.temi].join(' '))};
    });
    return {group, rows, earlier:past.contains(group)};
  });
  let searching = false, wasOpen = false;
  const filter = () => {
    const query = normalize(input.value);
    const words = query.split(' ');
    if (query && !searching) wasOpen = past.open;
    let total = 0, older = 0;
    for (const {group, rows, earlier} of groups) {
      let count = 0;
      for (const {row, text} of rows) {
        const match = words.every(word => /^\d{1,3}$/.test(word)
          ? Number(row.dataset.numero) === Number(word)
          : text.includes(word));
        row.hidden = !match;
        if (match) count++;
      }
      group.hidden = count === 0;
      total += count;
      if (earlier) older += count;
    }
    if (query) past.open = older > 0;
    else if (searching) past.open = wasOpen;
    past.hidden = older === 0;
    summary.textContent = query ? (older === 1 ? 'Una puntata precedente' : older+' puntate precedenti') : caption;
    clear.hidden = input.value === '';
    status.textContent = !query ? '' : !total ? 'Nessuna puntata trovata.' :
      total === 1 ? 'Una puntata trovata.' : total+' puntate trovate.';
    searching = Boolean(query);
  };
  box.hidden = false;
  input.addEventListener('input', filter);
  clear.addEventListener('click', () => { input.value = ''; filter(); input.focus(); });
  filter();
})();
