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
// Un collegamento condiviso apre direttamente il contenuto scelto.
function openSection() {
  const target = document.getElementById(location.hash.slice(1));
  if (target?.tagName === 'DETAILS' && target.closest('#lettori, #testo')) {
    target.open = true;
  }
}
openSection();
window.addEventListener('hashchange', openSection);
for (const trigger of document.querySelectorAll('[data-open]')) {
  trigger.onclick = () => {
    const target = document.getElementById(trigger.dataset.open);
    if (target) target.open = true;
  };
}
const viewer = find('#viewer'), content = find('.content'), txt = find('.transcript');
const closeViewer = () => viewer.close();
find('.bar button').onclick = closeViewer;
viewer.addEventListener('click', ev => { if(ev.target === viewer) closeViewer() });
viewer.onclose = () => {
  content.querySelector('video')?.pause();
  content.replaceChildren();
  viewer.querySelector(".feedback").textContent = "";
  document.documentElement.classList.remove('gallery');
};
for (const item of document.querySelectorAll('[data-film],[data-image]')) {
  item.onclick = ev => {
    if (ev.ctrlKey || ev.metaKey || ev.shiftKey || !viewer.showModal) return;
    ev.preventDefault();
    const isFilm = item.hasAttribute('data-film');
    const elem = document.createElement(isFilm ? 'video' : 'img');
    const title = item.dataset.title || item.dataset.info;
    viewer.setAttribute('aria-label',title);
    find('.bar b').textContent = title;
    txt.hidden = !item.dataset.txt;
    if (!txt.hidden) txt.href = item.dataset.txt;
    if (isFilm) {
      elem.controls = true;
      elem.playsInline = true;
      elem.setAttribute('aria-label',title);
      elem.onerror = () => {
        if (elem.parentNode !== content) return;
        const link = document.createElement('a');
        link.className = 'line fallback';
        link.href = item.href;
        link.textContent = 'Apri il video direttamente';
        content.replaceChildren(link);
      };
    } else {
      elem.alt = item.querySelector('img')?.alt || title;
      elem.tabIndex = 0;
      elem.setAttribute("role","button");
      elem.setAttribute("aria-label","Attiva o disattiva lo zoom");
      elem.onclick = () => elem.setAttribute("aria-pressed", String(elem.classList.toggle("large")));
      elem.onkeydown = event => { if (["Enter"," "].includes(event.key)) {event.preventDefault(); elem.click()} };
    }
    if (isFilm) window.setupFilm(elem,item.dataset.slug,item.dataset.next);
    document.querySelector('.clipshare').hidden = !isFilm;
    elem.src = item.href;
    content.replaceChildren(elem);
    document.documentElement.classList.add('gallery');
    viewer.showModal();
    if (isFilm) elem.play().catch(() => {});
  };
}
const notice = find('#notice');
let timeout;
function notify(message) {
  notice.textContent = message;
  clearTimeout(timeout);
  timeout = setTimeout(()=>notice.textContent='',3200);
}
for (const btn of document.querySelectorAll('.share')) {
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
      // Una volta uscito il prossimo capitolo, la pagina iniziale cambierà.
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
const lines = Array.from(document.querySelectorAll('.chapter p'));
function showBookmark() {
  try {
    resume.hidden = true;
    const saved = JSON.parse(localStorage.getItem(key));
    const link = Array.from(document.querySelectorAll('.episode [data-id]'))
      .find(a => a.dataset.id === saved?.id);
    if (!link || !Number.isInteger(saved.line) || saved.line < 1) return;
    if (saved.line >= Number(link.dataset.length)) return;
    resume.href = link.href.split('#')[0]+'#riga-'+saved.line;
    resume.textContent = 'Riprendi la lettura · '+link.firstChild.textContent.trim();
    resume.hidden = false;
  } catch {}
}
window.addEventListener('pageshow',showBookmark);
let pending;
function remember() {
  const y = 52;
  if (lines.length && lines.at(-1).getBoundingClientRect().bottom <= innerHeight &&
      lines[0].getBoundingClientRect().top < 0) {
    try {
      if (JSON.parse(localStorage.getItem(key))?.id === document.body.dataset.story) {
        localStorage.removeItem(key);
        resume.hidden = true;
      }
    } catch {}
    return;
  }
  if (!lines.length || lines[0].getBoundingClientRect().top > y ||
      lines.at(-1).getBoundingClientRect().bottom < y) return;
  const line = lines.findLastIndex(p => p.getBoundingClientRect().top <= y)+1;
  try {
    localStorage.setItem(key, JSON.stringify({id:document.body.dataset.story,line}));
    showBookmark();
  } catch {}
}
window.addEventListener('scroll',()=>{
  clearTimeout(pending);
  pending = setTimeout(remember,350);
},{passive:true});
window.addEventListener('pagehide',remember);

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
