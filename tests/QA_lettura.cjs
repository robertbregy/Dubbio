/* node tests/QA_lettura.cjs — player, primo accesso e segnalibro senza rete. */
'use strict';
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const source = name => readFileSync(join(__dirname,'../dist',name),'utf8');

function el() {
  return Object.assign(new EventTarget(), {
    dataset:{}, children:[], elements:{},
    querySelector(selector){return this.elements[selector] ?? null},
    append(...items){for(const child of items){child.parentElement=this;this.children.push(child)}},
    replaceChildren(...items){this.children=[];this.append(...items)},
    remove(){this.parentElement.children=this.parentElement.children.filter(e=>e!==this)},
    focus(){this.focused=true}, play(){return Promise.resolve()}, pause(){},
    setAttribute(k,v){this[k]=v}, hasAttribute(k){return k==='data-film'},
    click(modifiers={}){this.onclick({preventDefault(){},...modifiers})}
  });
}

function play(solo) {
  const doc=el(),win=el(),viewer=el(),screen=el(),content=el(),link=el(),after='«Nota a sorpresa.»';
  doc.body={dataset:{story:'test'}};
  doc.createElement=el;
  doc.getElementById=()=>null;
  doc.documentElement={classList:{add(){},remove(){}}};
  doc.querySelectorAll=s=>!solo && s==='[data-film],[data-image]'?[link]:[];
  if (solo) {
    const video=el();
    video.dataset.after=after;
    screen.append(video);
    doc.elements['.screen video']=video;
  } else {
    viewer.elements={'.bar button':el(),'.clipshare':el(),'.content':content,
                     '.transcript':el(),'.feedback':el(),'.bar b':el()};
    viewer.showModal=()=>{viewer.open=true};
    viewer.close=()=>{viewer.open=false;viewer.onclose()};
    link.dataset={slug:'test',film:'film.mp4',title:'Titolo',after};
    doc.elements['#viewer']=viewer;
  }
  new Function('window','document',source('corti.js'))(win,doc);
  if(!solo)link.click();
  const holder=solo?screen:content;
  const video=holder.children[0];
  assert.equal(holder.children.length,1);
  video.dispatchEvent(new Event('ended'));
  const [note,again,read,more]=holder.children[1].children;
  assert.equal(note.textContent,after);
  assert.equal(note.className,'after-credits');
  assert.equal(more.href,'index.html#puntate');
  assert.equal(read.href,'test.html#testo');
  if(!solo) {
    more.click({metaKey:true});assert(viewer.open);
    more.click();assert(!viewer.open);assert.equal(holder.children.length,0);
    link.click();holder.children[0].dispatchEvent(new Event('ended'));
    holder.children[1].children[2].click();assert(!viewer.open);
  } else {
    again.click();assert.equal(holder.children.length,1);assert(!video.inert);
  }
}
play(false);play(true);
console.log('OK · Uscita dal lettore, scheda separata, battuta dopo i titoli, replica');

const mark='Dubbio:elio:segnalibro';
const read=source('lettura.js');
const snippet=read.slice(read.indexOf('// Un solo segnalibro'),read.indexOf('// Sul touch la penna'));
assert(snippet.length>1000);
function reader({seen=false,line=0,start=1000,hash=''}={}) {
  const win=el(),doc=el(),viewer=el(),resume=el(),first=el(),question=el();
  first.elements.span=question;first.append(question);
  win.location={hash};
  doc.body={dataset:{story:'test'}};
  doc.documentElement={clientWidth:390};
  doc.elements={'#resume':resume,'#first-visit':first};
  const lines=Array.from({length:34},(_,i)=>({
    getBoundingClientRect:()=>({top:start+60*i,bottom:start+60*i+40})}));
  const link={dataset:{id:'test',length:34},href:'test.html#testo',firstChild:{textContent:'Prova'}};
  doc.querySelectorAll=s=>s==='.prose p'?lines:[link];
  const storage=new Map();
  if(seen)storage.set('dubbio:ultima-visita','1');
  if(line)storage.set(mark,JSON.stringify({id:'test',line}));
  const local={getItem:k=>storage.get(k)??null,setItem:(k,v)=>storage.set(k,v),removeItem:k=>storage.delete(k)};
  let now=10000,id=0;
  const timers=new Map();
  const timer=(fn,ms)=>{timers.set(++id,{fn,at:now+ms});return id};
  const tick=duration=>{now+=duration;for(const [i,t] of timers)if(now>=t.at){timers.delete(i);t.fn()}};
  new Function('window','document','viewer','find','localStorage','innerHeight','Date','setTimeout','clearTimeout',snippet)(
    win,doc,viewer,s=>doc.querySelector(s),local,780,{now:()=>now},timer,k=>timers.delete(k));
  function scroll(y,manual=true) {
    if(manual)win.dispatchEvent(new Event('touchmove'));
    start=y;win.dispatchEvent(new Event('scroll'));tick(1500);
  }
  win.dispatchEvent(new Event('pageshow'));
  return {scroll,storage,first,resume,win,doc,tick};
}
{
  const r=reader();
  assert.equal(r.first.children.length,1);
  r.scroll(-840);assert(r.first.hidden);assert(!r.resume.hidden);
  r.scroll(-1340);assert(!r.storage.has(mark));assert(r.resume.hidden);
  assert(!r.first.hidden);assert.equal(r.first.children.length,0);
  const back=reader({seen:true});assert(!back.first.hidden && !back.first.children.length);
}
{
  const r=reader({line:24,start:-1332,hash:'#riga-24'});
  r.tick(1300);assert(r.storage.has(mark));r.tick(100);assert(!r.storage.has(mark));
  const manual=reader({line:15,start:-792,hash:'#riga-15'});
  manual.tick(2000);assert.equal(JSON.parse(manual.storage.get(mark)).line,15);
  manual.scroll(-1340);assert(!manual.storage.has(mark));
  const skip=reader({line:15,start:-792,hash:'#riga-15'});
  skip.win.dispatchEvent(Object.assign(new Event('keydown'),{key:'End'}));
  skip.scroll(-1340,false);assert(skip.storage.has(mark));
  const other=reader({line:24,start:-1332,hash:'#riga-23'});
  other.tick(3500);assert(other.storage.has(mark));
}
console.log('OK · Prima visita, ritorno, ripresa vicino alla fine e salti senza cancellazione');
