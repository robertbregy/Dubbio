/* node tests/QA_galleria.cjs — galleria, condivisione e fallback senza rete */
'use strict';
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const source = readFileSync(require('node:path').join(__dirname,'../dist/corti.js'),'utf8');
const run = new Function('document','window','navigator','location','setTimeout','clearTimeout',
  'ResizeObserver','getComputedStyle','innerHeight',source);
function simulate(preview=false) {
  let focused, zoom;
  function el(tag) {
    const classes = new Set();
    return Object.assign(new EventTarget(), {
      tag, dataset:{}, attrs:{}, refs:{}, tabIndex:-1, children:[],
      classList:{add:c=>classes.add(c), remove:c=>classes.delete(c),
        toggle(c){if(classes.delete(c))return false; classes.add(c);return true}},
      setAttribute(k,v){this.attrs[k]=v},getAttribute(k){return this.attrs[k]},
      hasAttribute(k){return Object.hasOwn(this.attrs,k)},removeAttribute(k){delete this.attrs[k]},
      focus(){focused=this},play(){return Promise.resolve()},pause(){},
      querySelector(k){return this.refs[k] || null},
      replaceChildren(...items){this.children=items;for(const item of items)item.parentElement=this},
      click(){return this.onclick({preventDefault(){}})},remove(){if(this===zoom)zoom=null}
    });
  }
  const doc=el(),win=el(),modal=el(),content=el(),close=el(),image=el(),film=el(),target=el();
  const copy=el(),share=el(),feedback=el(),notice=el(),jobs=new Set(),out=[];
  doc.documentElement=el();
  if(preview)doc.documentElement.setAttribute('data-anteprima','');
  doc.refs={'#viewer':modal,'#notice':notice};
  doc.createElement=el;
  doc.getElementById=id=>id==='puntate'?target:null;
  doc.querySelectorAll=q=>({'[data-send]':[copy],'[data-film],[data-image]':[image,film]}[q]||[]);
  close.before=b=>zoom=b;
  modal.refs={'.content':content,'.bar button':close,'.bar b':el(),'.transcript':el(),
              '.clipshare':share,'.feedback':feedback};
  modal.showModal=()=>{modal.open=true;close.focus()};
  modal.close=()=>{modal.open=false;modal.onclose()};
  image.dataset.info='Striscia';
  image.closest=()=>({querySelector:()=>({alt:'Battuta di prova'})});
  film.setAttribute('data-film','v.mp4');
  film.dataset={slug:'uno',title:'Titolo',film:'v.mp4'};
  copy.dataset.send='racconto.html';
  win.location={protocol:'https:',href:'https://example.org/',hash:'#puntate'};
  win.requestAnimationFrame=cb=>cb();
  run(doc,win,{clipboard:{writeText:async v=>out.push(v)}},win.location,
    fn=>{jobs.add(fn);return fn},id=>jobs.delete(id));
  return {win,el,modal,content,close,image,film,copy,share,feedback,notice,out,jobs,target,
    zoom:()=>zoom,focus:()=>focused};
}

// Come nel browser, al ridimensionamento o a ogni variazione di altezza
// della striscia il vincolo della colonna deve essere ricalcolato.
function checkStrip() {
  const doc = {}, win = new EventTarget(), transcript = new EventTarget();
  win.visualViewport = new EventTarget();
  const viewport = win.visualViewport;
  viewport.height = 900;
  let fixed, observed, moved = 0, top = 26;
  const strip = {
    offsetHeight:842,
    classList:{toggle(name,on){assert.equal(name,'fits'); fixed=on}},
    querySelector:q=>q==='details'?transcript:null
  };
  class Observer {
    constructor(cb){observed=cb}
    observe(el){assert.equal(el,strip)}
  }
  doc.querySelector=q=>q==='aside#striscia'?strip:null;
  doc.querySelectorAll=()=>[];
  run(doc,win,{}, {},setTimeout,clearTimeout,Observer,()=>({top:top+'px'}),900);
  assert(fixed);
  viewport.height=390;
  win.dispatchEvent(new Event('resize'));
  assert(!fixed);
  viewport.height=900;
  viewport.dispatchEvent(new Event('resize'));
  assert(fixed);
  top=39; strip.offsetHeight=901; observed();
  assert(!fixed);
  transcript.getBoundingClientRect=()=>({top:-320});
  transcript.scrollIntoView=opts=>{assert.equal(opts.block,'start');moved++};
  transcript.open=true;
  transcript.dispatchEvent(new Event('toggle'));
  assert.equal(moved,1);
  transcript.open=false; top=26; strip.offsetHeight=842;
  transcript.dispatchEvent(new Event('toggle'));
  assert(fixed); assert.equal(moved,1);
}

(async()=>{
  checkStrip();
  const p=simulate();
  p.image.click();
  const z=p.zoom(), art=p.content.children[0];
  assert.equal(z.tag,'button');assert.equal(z.getAttribute('aria-pressed'),'false');
  assert.equal(art.alt,'Battuta di prova');assert.equal(z.getAttribute('aria-controls'),art.id);
  z.click();assert.equal(z.getAttribute('aria-pressed'),'true');
  art.click();assert.equal(z.getAttribute('aria-pressed'),'false');
  p.close.click();assert.equal(p.focus(),p.image);assert(!p.zoom());
  p.image.click();p.modal.dispatchEvent(new Event('cancel',{cancelable:true}));
  assert(!p.modal.open);assert.equal(p.focus(),p.image);
  for(const event of ['popstate','hashchange']){
    p.image.click();p.win.dispatchEvent(new Event(event));
    assert(!p.modal.open);assert.equal(p.focus(),p.target);assert(!p.zoom());
  }
  await p.copy.click();p.film.click();await p.share.click();
  assert.equal(p.out.length,2);assert.equal(p.jobs.size,2);
  p.close.click();assert.equal(p.feedback.textContent,'');assert.equal(p.notice.textContent,'Link copiato');
  for(const fn of p.jobs)fn();
  assert.equal(p.notice.textContent,'');
  const draft=simulate(true);
  draft.film.click();assert(draft.copy.hidden&&draft.share.hidden);
  assert(!draft.copy.onclick&&!draft.share.onclick);assert.equal(draft.out.length,0);
  for (const early of [true,false]) {
    const screen=p.el(),video=p.el();
    screen.replaceChildren(video);video.src='v.mp4';video.error=early;
    p.win.setupFilm(video,'test');
    if(!early)video.dispatchEvent(new Event('error'));
    assert.equal(screen.children[0].href,'v.mp4');
  }
  console.log('OK · Striscia adattiva, zoom, chiusura e cronologia, timer distinti, anteprima privata e recupero video');
})().catch(e=>{console.error(e);process.exitCode=1});
