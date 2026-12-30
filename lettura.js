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
