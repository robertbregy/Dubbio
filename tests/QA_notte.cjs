// node tests/QA_notte.cjs, dopo python3 build.py --solo-web
'use strict';
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const read = path => readFileSync(join(__dirname,'..',path),'utf8');
const src = read('dist/notte.js'), html = read('dist/secondo-dubbio.html');
const journal = JSON.parse(read('taccuino.json'));
const url = 'https://robertbregy.github.io/Dubbio/';
assert.match(html,/name="robots" content="noindex,nofollow/);
assert.equal((html.match(/<a /g)||[]).length, 1);
assert.equal((html.match(/<article>/g)||[]).length,journal.length);
assert.ok(html.includes('Sta tornando. <span>Chiudi.</span>'));
assert.ok(!html.includes('@@'));
function test(referrer, pagina='secondo-dubbio.html') {
  const win = new EventTarget(), doc = new EventTarget();
  const shown = new Set(), exit = {href:'index.html#elio',click(){this.clicked=true}};
  const pages = Array.from(html.matchAll(/<template data-dal="([^"]+)">/g), m=>({
    dataset:{dal:m[1]},content:m[1],replaceWith(content){
      assert.equal(this.dataset.dal,content);
      assert.ok(!shown.has(content));
      shown.add(content);
    }
  }));
  doc.querySelectorAll=selector=>{
    assert.equal(selector,'template[data-dal]');
    return pages.filter(p=>!shown.has(p.content) &&
      (!parents.has(p.content)||shown.has(parents.get(p.content))));
  };
  doc.querySelector=selector=>{assert.equal(selector,'footer a');return exit};
  doc.referrer=referrer;
  let now=Date.parse('2026-12-31T12:00:00+01:00'), timer;
  win.setTimeout=(fn,ms)=>timer={fn,ms};
  win.clearTimeout=()=>{timer=null};
  const parents = new Map(journal.flatMap(entry =>
    (entry.a_matita||[]).map(note=>[note.quando,entry.quando])));
  const run = new Function('window','document','Date','URL','location',src);
  run(win,doc,{now:()=>now,parse:Date.parse},URL,new URL(url+pagina));
  assert.equal(shown.size,0);
  const future=journal.flatMap(entry=>[entry,...(entry.a_matita||[])])
    .filter(entry=>Date.parse(entry.quando)>now)
    .sort((a,b)=>Date.parse(a.quando)-Date.parse(b.quando));
  assert.equal(pages.length,future.length);
  assert.equal(parents.size,2);
  for (const entry of future) {
    now=Date.parse(entry.quando)-1;
    win.dispatchEvent(new Event('pageshow'));
    assert.ok(!shown.has(entry.quando));
    assert.equal(timer.ms,1);
    now++;
    if (parents.has(entry.quando)) {
      timer.fn();
      assert.ok(shown.has(entry.quando));
    }
    doc.hidden=true;
    doc.dispatchEvent(new Event('visibilitychange'));
    assert.equal(shown.has(entry.quando),parents.has(entry.quando));
    doc.hidden=false;
    doc.dispatchEvent(new Event('visibilitychange'));
    assert.ok(shown.has(entry.quando));
  }
  assert.equal(shown.size, pages.length);
  assert.equal(timer,null);
  win.dispatchEvent(new Event('pageshow'));
  doc.dispatchEvent(Object.assign(new Event('keydown'),{key:'Escape'}));
  assert.equal(exit.clicked,true);
  return exit.href;
}
for (const ref of ['', 'https://example.org/','https://robertbregy.github.io/altro/','https://robertbregy.github.io/Dubbio/secondo-dubbio.html']) assert.equal(test(ref),'index.html#elio');
const foglio = 'secondo-dubbio-buona-la-prima.html';
for (const path of ['natale.html','verifica-eta.html','index.html','']) {
  assert.equal(test(url+path),url+path+'#dubbio');
  assert.equal(test(url+path, foglio),url+path+'#elio');
}
assert.equal(test('',foglio),'index.html#elio');
console.log('OK · Taccuino, date di apertura, secondo accesso, uscita ed Esc');
