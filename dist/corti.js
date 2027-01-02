(() => {
  const dialog = document.querySelector('#viewer');
  const notice = document.querySelector('#notice');
  const preview = document.documentElement?.hasAttribute?.('data-anteprima');
  const timers = new WeakMap();
  function clearFeedback(status) {
    clearTimeout(timers.get(status));
    timers.delete(status);
    status.textContent = '';
  }
  function copied(status) {
    // La pagina e il lettore hanno avvisi distinti, con scadenze indipendenti.
    if (status === notice && typeof window.notify === 'function') return window.notify('Link copiato',2400);
    clearFeedback(status);
    status.textContent = 'Link copiato';
    timers.set(status,setTimeout(() => clearFeedback(status),2400));
  }
  async function send(path, caption) {
    if (preview) return;
    const status = dialog?.open ? dialog.querySelector('.feedback') : notice;
    const url = new URL(path, location.protocol === 'file:' ? 'https://robertbregy.github.io/Dubbio/' : location.href).href;
    if (navigator.share) {
      try {
        await navigator.share({title:caption+' · Dubbio', text:caption, url});
        return;
      } catch (err) { if (err.name === 'AbortError') return; }
    }
    try {
      await navigator.clipboard.writeText(url);
      if (status === notice || dialog?.open) copied(status);
    } catch { window.prompt('Copia il collegamento',url); }
  }
  for (const button of document.querySelectorAll('[data-send]')) {
    button.hidden = !!preview;
    if (preview) continue;
    button.onclick = () => send(button.dataset.send,button.dataset.caption);
  }
  window.setupFilm = (video,slug,next,after) => {
    const fallback = () => {
      const holder = video.parentElement;
      if (!holder) return;
      const link = document.createElement('a');
      link.className = 'line fallback';
      link.href = video.currentSrc || video.src;
      link.textContent = 'Apri il video direttamente';
      const focused = document.activeElement === video;
      holder.replaceChildren(link);
      if (focused) link.focus({preventScroll:true});
    };
    // Nella pagina autonoma il caricamento può fallire prima dello script.
    if (video.error) return fallback();
    video.addEventListener('error',fallback,{once:true});
    if (dialog && !preview) dialog.querySelector('.clipshare').onclick = () =>
      send('corto-'+slug+'.html',video.getAttribute('aria-label'));
    video.addEventListener('ended',() => {
      const holder = video.parentElement;
      if (!holder || holder.querySelector('.end')) return;
      const panel = document.createElement('div');
      panel.className = 'end';
      if (after) {
        const note = document.createElement('p');
        note.className = 'after-credits';
        note.textContent = after;
        panel.append(note);
      }
      const replay = document.createElement('button');
      replay.textContent = 'Riguarda il corto';
      replay.className = 'btn hot';
      const read = document.createElement('a');
      read.href = (document.getElementById('testo') && slug === document.body.dataset.story ? '' : slug+'.html')+'#testo';
      read.textContent = 'Leggi il racconto';
      const leaveFilm = ev => {
        if (dialog?.open && !ev.ctrlKey && !ev.metaKey && !ev.shiftKey && !ev.altKey) dialog.close();
      };
      read.onclick = leaveFilm;
      const more = document.createElement('a');
      more.textContent = next ? 'Guarda il prossimo corto →' : 'Tutte le puntate →';
      more.href = next ? 'corto-'+next+'.html' : 'index.html#puntate';
      // Su index.html il salto a #puntate cambia solo l'ancora, lasciando aperto il dialogo.
      more.onclick = leaveFilm;
      if (next && dialog) more.onclick = ev => {
        const link = document.querySelector('[data-film][data-slug="'+next+'"]');
        if (!link || ev.ctrlKey || ev.metaKey || ev.shiftKey || ev.altKey) return leaveFilm(ev);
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
    const close = find('.bar button');
    let zoom, opener;
    function dismiss() {
      const trigger = opener;
      viewer.close();
      trigger?.focus({preventScroll:true});
    }
    close.autofocus = true;
    close.onclick = dismiss;
    viewer.addEventListener('cancel', ev => { ev.preventDefault(); dismiss() });
    viewer.addEventListener('click', ev => { if (ev.target === viewer) dismiss() });
    const resetViewer = () => {
      if (viewer.open) return;
      opener = undefined;
      content.querySelector('video')?.pause();
      content.replaceChildren();
      if (zoom) {
        content.removeAttribute('tabindex');
        zoom.remove();
        zoom = undefined;
      }
      clearFeedback(find('.feedback'));
      document.documentElement.classList.remove('gallery');
    };
    viewer.onclose = resetViewer;
    // Solo Esc, «Chiudi» e il tocco esterno tornano al comando iniziale.
    // Indietro o una nuova ancora hanno una destinazione propria.
    function navigated() {
      if (!viewer.open) return;
      viewer.close();
      document.documentElement.classList.remove('gallery');
      const hash = window.location.hash;
      window.requestAnimationFrame(() => {
        if (viewer.open || window.location.hash !== hash) return;
        const target = hash && document.getElementById(hash.slice(1));
        if (!target) return;
        if (target.tabIndex < 0) target.tabIndex = -1;
        target.focus({preventScroll:true});
      });
    }
    window.addEventListener('popstate', navigated);
    window.addEventListener('hashchange', navigated);
    window.addEventListener('pagehide', () => { if (viewer.open) viewer.close() });
    for (const item of document.querySelectorAll('[data-film],[data-image]')) {
      item.onclick = ev => {
        if (ev.ctrlKey || ev.metaKey || ev.shiftKey || ev.altKey || !viewer.showModal) return;
        if (!viewer.open && zoom) resetViewer();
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
          window.setupFilm(elem,item.dataset.slug,item.dataset.next,item.dataset.after);
        } else {
          // Anche «Ingrandisci», che non contiene un’immagine, apre la striscia
          // con la sua descrizione. Il comando di zoom è un pulsante separato.
          const art = item.querySelector('img') || item.closest('aside')?.querySelector('.art img');
          elem.alt = art?.alt || title;
          elem.id = 'immagine-aperta';
          zoom = document.createElement('button');
          zoom.type = 'button';
          zoom.textContent = 'Zoom';
          zoom.className = 'zoom';
          zoom.setAttribute('aria-controls',elem.id);
          zoom.setAttribute('aria-pressed','false');
          zoom.onclick = elem.onclick = () => {
            const large = elem.classList.toggle('large');
            zoom.setAttribute('aria-pressed',String(large));
            content.tabIndex = large ? 0 : -1;
            if (!large) content.scrollTop = content.scrollLeft = 0;
          };
          close.before(zoom);
        }
        find('.clipshare').hidden = !isFilm || !!preview;
        elem.src = source;
        content.replaceChildren(elem);
        document.documentElement.classList.add('gallery');
        if (!viewer.open) {
          opener = item;
          viewer.showModal();
        }
        if (isFilm) elem.play().catch(() => {});
      };
    }
  }
  if (dialog?.showModal) connectViewer(dialog);
  const solo = document.querySelector('.screen video');
  if (solo) window.setupFilm(solo,document.body.dataset.story,document.body.dataset.next,solo.dataset.after);
  // Se manca spazio, l’ultima vignetta e la trascrizione devono scorrere
  // con il racconto. Misuriamo anche quando il testo o i caratteri cambiano.
  const strip = document.querySelector('aside#striscia');
  if (strip && typeof ResizeObserver !== 'undefined') {
    const fit = () => {
      const top = parseFloat(getComputedStyle(strip).top) || 0;
      const room = Math.min(innerHeight, window.visualViewport?.height ?? innerHeight);
      strip.classList.toggle('fits',strip.offsetHeight + top + 10 <= room);
    };
    new ResizeObserver(fit).observe(strip);
    window.addEventListener('resize',fit);
    window.visualViewport?.addEventListener('resize',fit);
    fit();
    const transcript = strip.querySelector('details');
    transcript?.addEventListener('toggle',() => {
      fit();
      if (transcript.open && transcript.getBoundingClientRect().top < 0) {
        transcript.scrollIntoView({block:'start'});
      }
    });
  }
  const cat = document.querySelector('.farewell img');
  const logo = document.querySelector('header .logo img');
  if (!cat || !logo) return;

  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  const lastSeen = 'dubbio:ultima-visita';
  const quietUntil = 'dubbio:riposo';
  const penUntil = 'dubbio:matita';
  const pendingPen = 'dubbio:matita-in-attesa';
  const pendingYawn = 'dubbio:sbadiglio-in-attesa';
  const pawTicket = 'dubbio:impronta';
  const halfHour = 30 * 60 * 1000;
  const day = 24 * 60 * 60 * 1000;
  const between = (min, max) => min + Math.random() * (max - min);
  const available = () => !document.hidden && !dialog?.open && !motion.matches;
  let cancel = () => {};
  let reading = false;
  let yawnTicket;
  function forgetTickets() {
    try {
      sessionStorage.removeItem(pendingPen);
      sessionStorage.removeItem(pendingYawn);
      sessionStorage.removeItem(pawTicket);
    } catch {}
  }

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
        if (available() && !reading) {
          const quiet = Number(localStorage.getItem(quietUntil));
          if (now < quiet) {
            // L'impronta è già stata lasciata. Vale solo in questa scheda e per questa visita.
            const paw = JSON.parse(sessionStorage.getItem(pawTicket));
            if (paw && paw.until === quiet && Number.isFinite(paw.expires) &&
                now < paw.expires && paw.expires <= now + halfHour) leavePrint(paw);
            return;
          }
          const ticket = JSON.parse(sessionStorage.getItem(pendingPen));
          if (ticket && now < ticket.expires && ticket.story === document.body.dataset.story) {
            preparePen(ticket);
          } else {
            const yawn = JSON.parse(sessionStorage.getItem(pendingYawn));
            if (yawn && now < yawn.expires && yawn.expires <= now + halfHour &&
                yawn.target >= 120 && yawn.target <= 240 && Number.isInteger(yawn.seconds) &&
                yawn.seconds >= 0 && yawn.seconds <= Math.ceil(yawn.target)) {
              prepare(cat, true, yawn);
            }
          }
        }
        return;
      }
      cancel();
      if (now < Number(localStorage.getItem(quietUntil))) return;
    } catch { return; }
    forgetTickets();
    if (!available()) return;
    const chance = Math.random();
    if (chance < .04) {
      if (previous) prepare(logo, false);
    } else if (chance < .08) {
      prepare(cat, true);
    } else if (previous && chance < .10) {
      preparePen();
    } else if (previous && chance < .11) {
      leavePrint();
    }
  }

  function leavePrint(ticket) {
    const link = document.querySelector('#elio .speaker a');
    if (!link) return;
    const now = Date.now();
    if (!ticket) {
      try {
        if (now < Number(localStorage.getItem(quietUntil))) return;
        ticket = {expires:now + halfHour, until:now + between(3, 7) * day};
        sessionStorage.setItem(pawTicket, JSON.stringify(ticket));
        localStorage.setItem(quietUntil, String(ticket.until));
      } catch { return; }
    }
    if (ticket.expires <= now) return;
    cancel();
    link.classList.add('impronta');
    const stop = () => {
      clearTimeout(timer);
      link.classList.remove('impronta');
      cancel = () => {};
    };
    const timer = setTimeout(stop, ticket.expires - now);
    cancel = stop;
  }

  // Un tratto di matita solo se il lettore si è fermato sulla frase giusta.
  function preparePen(ticket) {
    const choices = document.querySelectorAll('.prose [data-graffio]');
    // La pagina iniziale conosce soltanto il numero di righe disponibili.
    const count = choices.length || Number(document.body.dataset.margini);
    if (!count || typeof IntersectionObserver === 'undefined') return;
    const free = () => {
      try {
        const now = Date.now();
        return now >= Number(localStorage.getItem(penUntil)) &&
               now >= Number(localStorage.getItem(quietUntil));
      } catch { return false; }
    };
    if (!free()) return;
    if (!ticket) {
      ticket = {story:document.body.dataset.story, index:Math.floor(Math.random() * count),
                expires:Date.now() + halfHour};
      try { sessionStorage.setItem(pendingPen, JSON.stringify(ticket)); } catch {}
    }
    const phrase = choices[ticket.index];
    if (!phrase) return;
    cancel();
    // Una sola riga riservata in anticipo nella visita estratta. L'inchiostro
    // diventa visibile dopo la sosta senza ricomporre il testo di Elio.
    const note = phrase.parentElement.querySelector('.postilla');
    if (!note) return;
    if (!phrase.classList.contains('a-margine')) {
      phrase.classList.add('a-margine');
      note.textContent = phrase.dataset.graffio;
      window.addEventListener('pagehide', () => {
        phrase.classList.remove('annotato');
        phrase.classList.remove('a-margine');
        note.textContent = '';
      }, {once:true});
    }
    let pause, visible = false;
    const wait = () => {
      clearTimeout(pause);
      if (visible && available()) pause = setTimeout(write, between(1400, 3400));
    };
    const stop = () => {
      clearTimeout(pause);
      document.removeEventListener('scroll', wait);
      window.removeEventListener('resize', wait);
      dialog?.removeEventListener?.('close', wait);
      observer.disconnect();
      cancel = () => {};
    };
    const write = () => {
      if (cancel !== stop) return;
      const box = phrase.getBoundingClientRect();
      if (!free() || Date.now() >= ticket.expires) return stop();
      // Il bordo della finestra o il lettore video possono coprire la nota.
      // Si aspetta una nuova sosta sulla stessa frase, senza ritentare la sorte.
      if (!available() || box.top < 0 || box.bottom > innerHeight - 32 ||
          note.getBoundingClientRect().bottom > innerHeight - 4) return;
      try {
        const now = Date.now();
        localStorage.setItem(penUntil, String(now + between(21, 45) * day));
        localStorage.setItem(quietUntil, String(now + between(3, 7) * day));
      } catch { return stop(); }
      forgetTickets();
      phrase.classList.add('annotato');
      stop();
    };
    const observer = new IntersectionObserver(entries => {
      if (cancel !== stop) return;
      visible = entries.some(entry => entry.intersectionRatio >= .85);
      wait();
    }, {threshold:[.85,1]});
    cancel = stop;
    document.addEventListener('scroll', wait, {passive:true});
    window.addEventListener('resize', wait);
    dialog?.addEventListener?.('close', wait);
    observer.observe(phrase);
  }

  function prepare(face, yawn, ticket) {
    cancel();
    if (yawn && typeof IntersectionObserver === 'undefined') return;
    const normal = face.getAttribute('src');
    const pose = new Image();
    let ready = false;
    pose.onload = () => { ready = true; };
    pose.src = yawn ? 'sbadiglio.svg' : 'occhiolino.svg';
    let delay, clock, observer;
    const stop = () => {
      reading = false;
      yawnTicket = undefined;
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
      reading = false;
      yawnTicket = undefined;
      forgetTickets();
      face.src = pose.src;
      if (yawn) face.classList.add('sleepy');
      delay = setTimeout(stop, yawn ? 2200 : between(400, 750));
    }
    if (!yawn) {
      delay = setTimeout(show, between(1800, 5200));
      return;
    }

    // Solo il tempo di lettura in primo piano. Una scheda dimenticata non conta.
    yawnTicket = ticket || {target:between(120, 240),seconds:0,expires:Date.now()+halfHour};
    reading = true;
    document.addEventListener('scroll', activity, {passive:true});
    document.addEventListener('keydown', activity);
    document.addEventListener('pointerdown', activity, {passive:true});
    const waitForCat = () => {
      clearInterval(clock);
      observer = new IntersectionObserver(entries => {
        if (cancel !== stop || !entries.some(entry => entry.intersectionRatio >= .95)) return;
        observer.disconnect();
        delay = setTimeout(show, between(350, 1800));
      }, {threshold:.95});
      observer.observe(face);
    };
    if (yawnTicket.seconds >= yawnTicket.target) return waitForCat();
    clock = setInterval(() => {
      if (!available() || Date.now() - lastAction > 90000) return;
      if (++yawnTicket.seconds >= yawnTicket.target) waitForCat();
    }, 1000);
  }

  function leave(event) {
    try { localStorage.setItem(lastSeen, String(Date.now())); } catch {}
    // Il tempo già letto segue il lettore dalla copertina al racconto.
    if (yawnTicket) {
      try { sessionStorage.setItem(pendingYawn, JSON.stringify(yawnTicket)); } catch {}
    }
    if (!reading || event.type === 'pagehide') cancel();
  }
  document.addEventListener('visibilitychange', event => document.hidden ? leave(event) : arrive());
  window.addEventListener('pagehide', leave);
  window.addEventListener('pageshow', event => { if (event.persisted) arrive(); });
  motion.addEventListener('change', () => { if (motion.matches) { cancel(); forgetTickets(); } });
  arrive();
})();
