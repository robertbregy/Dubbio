(() => {
  const dialog = document.querySelector('#viewer');
  const notice = document.querySelector('#notice');
  let timer;
  async function send(path, caption) {
    const url = new URL(path, location.protocol === 'file:' ? 'https://robertbregy.github.io/Dubbio/' : location.href).href;
    if (navigator.share) {
      try {
        await navigator.share({title:caption+' · Dubbio', text:caption, url});
        return;
      } catch (err) { if (err.name === 'AbortError') return; }
    }
    try {
      await navigator.clipboard.writeText(url);
      const status = dialog?.open ? dialog.querySelector('.feedback') : notice;
      status.textContent = 'Link copiato';
      clearTimeout(timer);
      timer = setTimeout(() => status.textContent = '',2400);
    } catch { window.prompt('Copia il collegamento',url); }
  }
  for (const button of document.querySelectorAll('[data-send]')) {
    button.hidden = false;
    button.onclick = () => send(button.dataset.send,button.dataset.caption);
  }
  window.setupFilm = (video,slug,next) => {
    if (dialog) dialog.querySelector('.clipshare').onclick = () =>
      send('corto-'+slug+'.html',video.getAttribute('aria-label'));
    video.addEventListener('ended',() => {
      const holder = video.parentElement;
      if (!holder || holder.querySelector('.end')) return;
      const panel = document.createElement('div');
      panel.className = 'end';
      const replay = document.createElement('button');
      replay.textContent = 'Riguarda il corto';
      replay.className = 'btn hot';
      const read = document.createElement('a');
      read.href = (dialog && slug === document.body.dataset.story ? '' : slug+'.html')+'#testo';
      read.textContent = 'Leggi il racconto';
      read.onclick = () => { if (dialog) dialog.close(); };
      const more = document.createElement('a');
      more.textContent = next ? 'Guarda il prossimo corto →' : 'Tutti i capitoli →';
      more.href = next ? 'corto-'+next+'.html' : 'index.html#puntate';
      if (next && dialog) more.onclick = ev => {
        const link = document.querySelector('[data-film][data-slug="'+next+'"]');
        if (!link || ev.ctrlKey || ev.metaKey) return;
        ev.preventDefault();
        link.click();
        dialog.querySelector('.bar button').focus();
      };
      replay.onclick = () => {
        panel.remove();
        video.inert = false;
        video.currentTime = 0;
        video.focus();
        video.play().catch(()=>{});
      };
      panel.append(replay,read,more);
      video.inert = true;
      holder.append(panel);
      if (dialog || document.activeElement === video) replay.focus({preventScroll:true});
    });
  };
  const solo = document.querySelector('.screen video');
  if (solo) window.setupFilm(solo,document.body.dataset.story,document.body.dataset.next);
  const cat = document.querySelector('.farewell img');
  if (!cat || matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  const logo = document.querySelector('header .logo img');
  try {
    const visits = Number(localStorage.getItem('dubbio:visits') || 0)+1;
    localStorage.setItem('dubbio:visits',String(visits));
    if (visits%3===0) logo.src = 'occhiolino.svg';
  } catch {}
  let elapsed=0;
  const clock = setInterval(()=>{
    if (document.hidden || dialog?.open) return;
    if (++elapsed < 120) return;
    clearInterval(clock);
    // Il gatto sbadiglia solo quando arriva nel campo visivo.
    const observer = new IntersectionObserver(entries=>{
      if (!entries.some(entry=>entry.isIntersecting)) return;
      observer.disconnect();
      cat.src='sbadiglio.svg';
      cat.classList.add('sleepy');
      setTimeout(()=>cat.src='gatto.svg',2200);
    });
    observer.observe(cat);
  },1000);
})();
