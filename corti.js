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
      read.href = (document.getElementById('testo') && slug === document.body.dataset.story ? '' : slug+'.html')+'#testo';
      read.textContent = 'Leggi il racconto';
      read.onclick = () => { if (dialog) dialog.close(); };
      const more = document.createElement('a');
      more.textContent = next ? 'Guarda il prossimo corto →' : 'Tutte le puntate →';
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
  // Un unico lettore condiviso fra le pagine dei racconti e delle vignette.
  function connectViewer(viewer) {
    const find = selector => viewer.querySelector(selector);
    const content = find('.content'), txt = find('.transcript');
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
        const source = item.dataset.film || item.href;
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
            link.href = source;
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
        find('.clipshare').hidden = !isFilm;
        elem.src = source;
        content.replaceChildren(elem);
        document.documentElement.classList.add('gallery');
        if (!viewer.open) viewer.showModal();
        if (isFilm) elem.play().catch(() => {});
      };
    }
  }
  if (dialog?.showModal) connectViewer(dialog);
  const solo = document.querySelector('.screen video');
  if (solo) window.setupFilm(solo,document.body.dataset.story,document.body.dataset.next);
  const cat = document.querySelector('.farewell img');
  const logo = document.querySelector('header .logo img');
  if (!cat || !logo) return;

  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  const lastSeen = 'dubbio:ultima-visita';
  const quietUntil = 'dubbio:riposo';
  const penUntil = 'dubbio:matita';
  const pendingPen = 'dubbio:matita-in-attesa';
  const halfHour = 30 * 60 * 1000;
  const day = 24 * 60 * 60 * 1000;
  const between = (min, max) => min + Math.random() * (max - min);
  const available = () => !document.hidden && !dialog?.open && !motion.matches;
  let cancel = () => {};
  let reading = false;

  // Un solo gesto possibile per visita, anche passando da una puntata all'altra.
  function arrive() {
    if (document.hidden) return;
    const now = Date.now();
    let previous;
    try {
      previous = Number(localStorage.getItem(lastSeen));
      localStorage.setItem(lastSeen, String(now));
      if (now - previous < halfHour) {
        // «Leggi la puntata» può portare dalla home a un'altra pagina.
        // Si conserva l'estrazione iniziale, senza provare di nuovo.
        if (available() && !reading && now >= Number(localStorage.getItem(quietUntil))) {
          const ticket = JSON.parse(sessionStorage.getItem(pendingPen));
          if (ticket && now < ticket.expires && ticket.story === document.body.dataset.story) {
            preparePen(ticket);
          }
        }
        return;
      }
      cancel();
      if (now < Number(localStorage.getItem(quietUntil))) return;
    } catch { return; }
    try { sessionStorage.removeItem(pendingPen); } catch {}
    if (!available()) return;
    const chance = Math.random();
    if (chance < .02) {
      if (previous) prepare(logo, false);
    } else if (chance < .04) {
      prepare(cat, true);
    } else if (previous && chance < .05) {
      preparePen();
    }
  }

  // Un tratto di matita solo se il lettore si è fermato sulla frase giusta.
  function preparePen(ticket) {
    const choices = document.querySelectorAll('.prose [data-graffio]');
    if (!choices.length || typeof IntersectionObserver === 'undefined') return;
    const free = () => {
      try {
        const now = Date.now();
        return now >= Number(localStorage.getItem(penUntil)) &&
               now >= Number(localStorage.getItem(quietUntil));
      } catch { return false; }
    };
    if (!free()) return;
    if (!ticket) {
      ticket = {story:document.body.dataset.story, index:Math.floor(Math.random() * choices.length),
                expires:Date.now() + halfHour};
      try { sessionStorage.setItem(pendingPen, JSON.stringify(ticket)); } catch {}
    }
    const phrase = choices[ticket.index];
    if (!phrase) return;
    cancel();
    let pause, visible = false;
    const wait = () => {
      clearTimeout(pause);
      if (visible && available()) pause = setTimeout(write, between(1400, 3400));
    };
    const stop = () => {
      clearTimeout(pause);
      document.removeEventListener('scroll', wait);
      observer.disconnect();
      cancel = () => {};
    };
    const write = () => {
      if (cancel !== stop) return;
      const box = phrase.getBoundingClientRect();
      if (!available() || !free() || Date.now() >= ticket.expires ||
          box.top < 0 || box.bottom > innerHeight - 32) return stop();
      try {
        const now = Date.now();
        localStorage.setItem(penUntil, String(now + between(21, 45) * day));
        localStorage.setItem(quietUntil, String(now + between(3, 7) * day));
      } catch { return stop(); }
      try { sessionStorage.removeItem(pendingPen); } catch {}
      const note = phrase.parentElement.querySelector('.postilla');
      note.textContent = phrase.dataset.graffio;
      phrase.classList.add('annotato');
      window.addEventListener('pagehide', () => {
        phrase.classList.remove('annotato');
        note.textContent = '';
      }, {once:true});
      stop();
    };
    const observer = new IntersectionObserver(entries => {
      if (cancel !== stop) return;
      visible = entries.some(entry => entry.intersectionRatio >= .85);
      wait();
    }, {threshold:.85});
    cancel = stop;
    document.addEventListener('scroll', wait, {passive:true});
    observer.observe(phrase);
  }

  function prepare(face, yawn) {
    const normal = face.getAttribute('src');
    const pose = new Image();
    let ready = false;
    pose.onload = () => { ready = true; };
    pose.src = yawn ? 'sbadiglio.svg' : 'occhiolino.svg';
    let delay, clock, observer;
    const stop = () => {
      reading = false;
      clearInterval(clock);
      clearTimeout(delay);
      observer?.disconnect();
      document.removeEventListener('scroll', activity);
      document.removeEventListener('keydown', activity);
      document.removeEventListener('pointerdown', activity);
      if (face.getAttribute('src') !== normal) face.src = normal;
      face.classList.remove('sleepy');
      cancel = () => {};
    };
    cancel = stop;
    let lastAction = Date.now();
    const activity = () => { lastAction = Date.now(); };
    function show() {
      if (cancel !== stop) return;
      const rect = face.getBoundingClientRect();
      if (!ready || !available() || rect.top < 0 || rect.bottom > innerHeight) return stop();
      try {
        // Anche una seconda scheda può aver già incontrato Dubbio.
        const now = Date.now();
        if (now < Number(localStorage.getItem(quietUntil))) return stop();
        localStorage.setItem(quietUntil, String(now + between(3, 7) * day));
      } catch { return stop(); }
      face.src = pose.src;
      if (yawn) face.classList.add('sleepy');
      delay = setTimeout(stop, yawn ? 2200 : between(400, 750));
    }
    if (!yawn) {
      delay = setTimeout(show, between(1800, 5200));
      return;
    }

    // Solo il tempo di lettura in primo piano. Una scheda dimenticata non conta.
    const target = between(120, 240);
    let seconds = 0;
    reading = true;
    document.addEventListener('scroll', activity, {passive:true});
    document.addEventListener('keydown', activity);
    document.addEventListener('pointerdown', activity, {passive:true});
    clock = setInterval(() => {
      if (!available() || Date.now() - lastAction > 90000) return;
      if (++seconds < target) return;
      reading = false;
      clearInterval(clock);
      observer = new IntersectionObserver(entries => {
        if (cancel !== stop || !entries.some(entry => entry.intersectionRatio >= .95)) return;
        observer.disconnect();
        delay = setTimeout(show, between(350, 1800));
      }, {threshold:.95});
      observer.observe(face);
    }, 1000);
  }

  function leave(event) {
    try { localStorage.setItem(lastSeen, String(Date.now())); } catch {}
    if (!reading || event.type === 'pagehide') cancel();
  }
  document.addEventListener('visibilitychange', event => document.hidden ? leave(event) : arrive());
  window.addEventListener('pagehide', leave);
  window.addEventListener('pageshow', event => { if (event.persisted) arrive(); });
  motion.addEventListener('change', () => { if (motion.matches) cancel(); });
  arrive();
})();
