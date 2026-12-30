const find = s => document.querySelector(s);
const menu = find('#toggle');
const setMenu = open => {
  menu.setAttribute('aria-expanded', String(open));
  find('.head').classList.toggle('active', open);
};
menu.onclick = () => setMenu(menu.getAttribute('aria-expanded') !== 'true');
document.addEventListener('click', ev => {
  if (!menu.contains(ev.target)) setMenu(false);
});
document.addEventListener('keydown', ev => {
  if (ev.key === 'Escape' && menu.getAttribute('aria-expanded') === 'true') {
    setMenu(false);
    menu.focus();
  }
});
const info = find('#originale');
if (info) {
  if(location.hash === '#originale') info.open = true;
  find('[data-post]').onclick = () => { info.open = true };
}
const viewer = find('#viewer'), content = find('.content'), txt = find('.transcript');
const closeViewer = () => viewer.close();
find('.bar button').onclick = closeViewer;
viewer.addEventListener('click', ev => { if(ev.target === viewer) closeViewer() });
viewer.onclose = () => {
  content.querySelector('video')?.pause();
  content.replaceChildren();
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
    elem.src = item.href;
    txt.hidden = !item.dataset.txt;
    if (!txt.hidden) txt.href = item.dataset.txt;
    if (isFilm) {
      elem.controls = true;
      elem.playsInline = true;
      elem.setAttribute('aria-label',title);
    } else {
      elem.alt = item.querySelector('img')?.alt || title;
      elem.tabIndex = 0;
      elem.setAttribute("role","button");
      elem.setAttribute("aria-label","Attiva o disattiva lo zoom");
      elem.onclick = () => elem.setAttribute("aria-pressed", String(elem.classList.toggle("large")));
      elem.onkeydown = event => { if (["Enter"," "].includes(event.key)) {event.preventDefault(); elem.click()} };
    }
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
for (const btn of document.querySelectorAll('.share')) btn.onclick = async () => {
  const text = btn.previousElementSibling.textContent + ' — Dubbio, di Robert Bregy';
  if (navigator.share) {
    try { await navigator.share({title:'Dubbio',text}); return; }
    catch (err) { if (err.name === 'AbortError') return }
  }
  try {
    await navigator.clipboard.writeText(text);
    notify('Domanda copiata');
  } catch {
    const r = document.createRange();
    r.selectNodeContents(btn.previousElementSibling);
    const sel = getSelection();
    sel.removeAllRanges();
    sel.addRange(r);
    notify(document.execCommand('copy') ? 'Domanda copiata' : 'Copia il testo selezionato');
  }
};

// Un solo segnalibro per la raccolta, conservato nel browser.
const key = 'Dubbio:elio:segnalibro';
const resume = find('#resume');
const lines = Array.from(document.querySelectorAll('.chapter p'));
function showBookmark() {
  try {
    const saved = JSON.parse(localStorage.getItem(key));
    const link = Array.from(document.querySelectorAll('.episode [data-id]'))
      .find(a => a.dataset.id === saved?.id);
    if (!link || !Number.isInteger(saved.line) || saved.line < 1) return;
    resume.href = link.href.split('#')[0]+'#riga-'+saved.line;
    resume.textContent = 'Riprendi la lettura · '+link.textContent;
    resume.hidden = false;
  } catch {}
}
window.addEventListener('pageshow',showBookmark);
let pending;
function remember() {
  const y = 52;
  if (!lines.length || lines[0].getBoundingClientRect().top > y ||
      lines.at(-1).getBoundingClientRect().bottom < y) return;
  const line = lines.findLastIndex(p => p.getBoundingClientRect().top <= y)+1;
  try {
    localStorage.setItem(key, JSON.stringify({id:document.body.dataset.story,line}));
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
